import argparse
import sys
import getpass
import json
from typing import Optional
from vaulty_cli.client import VaultyClient
from vaulty_cli.config import load_config, save_config, clear_config

try:
    import pyperclip
    HAS_CLIPBOARD = True
except ImportError:
    HAS_CLIPBOARD = False

PROJECT_ID_CACHE: Optional[int] = None


def get_client(config: dict) -> VaultyClient:
    client = VaultyClient(config["server_url"], config.get("access_token"))
    client.refresh_token = config.get("refresh_token")
    return client


def find_project_id_by_name(client: VaultyClient, name: str) -> int:
    projects = client.list_projects()
    for p in projects:
        if p["name"].lower() == name.lower():
            return p["id"]
    raise Exception(f"Project '{name}' not found. Use 'vaulty projects' to list available projects.")


def find_secret_id_by_name(client: VaultyClient, project_id: int, name: str) -> int:
    secrets = client.list_secrets(project_id)
    for s in secrets:
        if s["name"].lower() == name.lower():
            return s["id"]
    raise Exception(f"Secret '{name}' not found in project.")


def cmd_login(args, config: dict):
    client = get_client(config)
    password = args.password
    if password is None:
        password = getpass.getpass("Password: ")
    try:
        data = client.login(args.email, password)
        config["access_token"] = data["access_token"]
        config["refresh_token"] = data["refresh_token"]
        save_config(config)
        user = client.whoami()
        print(f"Logged in as {user['username']} ({user['email']})")
    except Exception as e:
        print(f"Login failed: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_register(args, config: dict):
    client = get_client(config)
    password = args.password
    if password is None:
        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match", file=sys.stderr)
            sys.exit(1)
    try:
        data = client.register(args.email, args.username, password)
        config["access_token"] = data["access_token"]
        config["refresh_token"] = data["refresh_token"]
        save_config(config)
        user = client.whoami()
        print(f"Registered and logged in as {user['username']} ({user['email']})")
    except Exception as e:
        print(f"Registration failed: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_whoami(args, config: dict):
    client = get_client(config)
    try:
        user = client.whoami()
        print(f"Username:    {user['username']}")
        print(f"Email:       {user['email']}")
        print(f"User ID:     {user['id']}")
        print(f"Superuser:   {user['is_superuser']}")
        print(f"Created:     {user.get('created_at', 'N/A')}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_logout(args, config: dict):
    client = get_client(config)
    try:
        client._request("POST", "/api/v1/auth/logout")
        clear_config()
        print("Logged out successfully.")
    except Exception as e:
        print(f"Logout failed: {e}", file=sys.stderr)
        clear_config()
    finally:
        client.close()


def cmd_projects(args, config: dict):
    client = get_client(config)
    try:
        projects = client.list_projects()
        if not projects:
            print("No projects found.")
            return
        print(f"{'ID':<6} {'Name':<30} {'Description':<40} {'Created':<20}")
        print("-" * 96)
        for p in projects:
            desc = (p.get("description") or "")[:38]
            created = p.get("created_at", "")[:19].replace("T", " ")
            print(f"{p['id']:<6} {p['name']:<30} {desc:<40} {created:<20}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_project_create(args, config: dict):
    client = get_client(config)
    try:
        project = client.create_project(args.name, args.description or "")
        print(f"Project created: {project['name']} (ID: {project['id']})")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_project_delete(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        confirm = input(f"Are you sure you want to delete project '{args.project}' and ALL its secrets? [y/N]: ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return
        client.delete_project(project_id)
        print(f"Project '{args.project}' deleted.")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_members(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        members = client.list_members(project_id)
        if not members:
            print("No members found.")
            return
        print(f"{'User ID':<10} {'Username':<25} {'Email':<35} {'Role':<10}")
        print("-" * 80)
        for m in members:
            user = m.get("user", {})
            username = user.get("username", str(m["user_id"]))
            email = user.get("email", "")
            print(f"{m['user_id']:<10} {username:<25} {email:<35} {m['role']:<10}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_member_add(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        member = client.add_member(project_id, args.user_id, args.role)
        print(f"User {args.user_id} added to project '{args.project}' as {member['role']}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_member_remove(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        client.remove_member(project_id, args.user_id)
        print(f"User {args.user_id} removed from project '{args.project}'.")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_secrets(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        secrets = client.list_secrets(project_id)
        if not secrets:
            print("No secrets in this project.")
            return
        print(f"{'ID':<6} {'Name':<40} {'Updated':<20}")
        print("-" * 66)
        for s in secrets:
            updated = s.get("updated_at", "")[:19].replace("T", " ")
            print(f"{s['id']:<6} {s['name']:<40} {updated:<20}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_get(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        secret_id = find_secret_id_by_name(client, project_id, args.name)
        value = client.get_secret_value(secret_id)
        if args.copy and HAS_CLIPBOARD:
            pyperclip.copy(value)
            print(f"Value for '{args.name}' copied to clipboard.")
        elif args.copy:
            print("Clipboard support not available (install pyperclip). Printing value instead:")
            print(value)
        else:
            print(value)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_set(args, config: dict):
    client = get_client(config)
    try:
        value = args.value
        if value is None:
            value = getpass.getpass(f"Enter value for '{args.name}': ")
        project_id = find_project_id_by_name(client, args.project)
        secrets = client.list_secrets(project_id)
        existing_id = None
        for s in secrets:
            if s["name"].lower() == args.name.lower():
                existing_id = s["id"]
                break
        if existing_id:
            client.update_secret(existing_id, value)
            print(f"Secret '{args.name}' updated in project '{args.project}'.")
        else:
            client.create_secret(project_id, args.name, value)
            print(f"Secret '{args.name}' created in project '{args.project}'.")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_delete(args, config: dict):
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        secret_id = find_secret_id_by_name(client, project_id, args.name)
        confirm = input(f"Delete secret '{args.name}'? [y/N]: ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return
        client.delete_secret(secret_id)
        print(f"Secret '{args.name}' deleted.")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_export(args, config: dict):
    """Export all secrets from a project as KEY=VALUE pairs (for use in .env files)."""
    client = get_client(config)
    try:
        project_id = find_project_id_by_name(client, args.project)
        secrets = client.list_secrets(project_id)
        output_lines = []
        for s in secrets:
            value = client.get_secret_value(s["id"])
            output_lines.append(f"{s['name']}={value}")
        output = "\n".join(output_lines)
        if args.output:
            with open(args.output, "w") as f:
                f.write(output)
            print(f"Exported {len(secrets)} secrets to {args.output}")
        else:
            print(output)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def cmd_audit(args, config: dict):
    client = get_client(config)
    try:
        project_id = None
        if args.project:
            project_id = find_project_id_by_name(client, args.project)
        logs = client.get_audit_logs(project_id=project_id, action=args.action, limit=args.limit)
        if not logs:
            print("No audit logs found.")
            return
        print(f"{'Timestamp':<22} {'Action':<20} {'User':<8} {'Resource':<20} {'Details'}")
        print("-" * 100)
        for log in logs:
            ts = log["timestamp"][:19].replace("T", " ")
            action = log["action"][:18]
            user_id = str(log.get("user_id", "-"))[:6]
            resource = f"{log.get('resource_type', '') or ''}#{log.get('resource_id', '') or ''}"[:18]
            details = (log.get("details") or "")[:40]
            print(f"{ts:<22} {action:<20} {user_id:<8} {resource:<20} {details}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(
        prog="vaulty",
        description="Vaulty CLI — secure secret manager client",
        epilog="Run 'vaulty <command> --help' for more information on a command.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # login
    login_parser = subparsers.add_parser("login", help="Login to Vaulty server")
    login_parser.add_argument("--email", required=True, help="User email")
    login_parser.add_argument("--password", help="Password (will prompt if not provided)")

    # register
    register_parser = subparsers.add_parser("register", help="Register a new account")
    register_parser.add_argument("--email", required=True, help="User email")
    register_parser.add_argument("--username", required=True, help="Username")
    register_parser.add_argument("--password", help="Password (will prompt if not provided)")

    # whoami
    subparsers.add_parser("whoami", help="Show current user info")

    # logout
    subparsers.add_parser("logout", help="Logout and clear stored tokens")

    # projects
    projects_parser = subparsers.add_parser("projects", help="List your projects")
    projects_parser.add_argument("--create", metavar="NAME", help="Create a new project")
    projects_parser.add_argument("--description", help="Description for new project")
    projects_parser.add_argument("--delete", metavar="PROJECT", dest="delete_project", help="Delete a project by name")

    # members
    members_parser = subparsers.add_parser("members", help="List project members")
    members_parser.add_argument("--project", required=True, help="Project name")
    members_parser.add_argument("--add", metavar="USER_ID", type=int, dest="add_user", help="Add a member by user ID")
    members_parser.add_argument("--role", choices=["reader", "writer", "admin"], default="reader", help="Role for new member")
    members_parser.add_argument("--remove", metavar="USER_ID", type=int, dest="remove_user", help="Remove a member by user ID")

    # secrets
    secrets_parser = subparsers.add_parser("secrets", help="List secrets in a project")
    secrets_parser.add_argument("--project", required=True, help="Project name")

    # get
    get_parser = subparsers.add_parser("get", help="Get a secret value")
    get_parser.add_argument("name", help="Secret name")
    get_parser.add_argument("--project", required=True, help="Project name")
    get_parser.add_argument("--copy", action="store_true", help="Copy value to clipboard instead of printing")

    # set
    set_parser = subparsers.add_parser("set", help="Set or update a secret")
    set_parser.add_argument("name", help="Secret name")
    set_parser.add_argument("value", nargs="?", help="Secret value (will prompt securely if not provided)")
    set_parser.add_argument("--project", required=True, help="Project name")

    # delete
    delete_parser = subparsers.add_parser("delete", help="Delete a secret")
    delete_parser.add_argument("name", help="Secret name")
    delete_parser.add_argument("--project", required=True, help="Project name")

    # export
    export_parser = subparsers.add_parser("export", help="Export secrets as KEY=VALUE pairs")
    export_parser.add_argument("--project", required=True, help="Project name")
    export_parser.add_argument("--output", "-o", help="Write to file instead of stdout")

    # audit
    audit_parser = subparsers.add_parser("audit", help="View audit logs (requires superuser for global)")
    audit_parser.add_argument("--project", help="Filter by project name")
    audit_parser.add_argument("--action", help="Filter by action type (e.g. view_secret, create_secret)")
    audit_parser.add_argument("--limit", type=int, default=50, help="Number of entries (default: 50)")

    args = parser.parse_args()
    config = load_config()

    if args.command == "login":
        cmd_login(args, config)
    elif args.command == "register":
        cmd_register(args, config)
    elif args.command == "whoami":
        cmd_whoami(args, config)
    elif args.command == "logout":
        cmd_logout(args, config)
    elif args.command == "projects":
        if hasattr(args, 'delete_project') and args.delete_project:
            cmd_project_delete(args, config)
        elif hasattr(args, 'create') and args.create:
            args.name = args.create
            args.description = getattr(args, 'description', None)
            cmd_project_create(args, config)
        else:
            cmd_projects(args, config)
    elif args.command == "members":
        if hasattr(args, 'add_user') and args.add_user:
            args.user_id = args.add_user
            cmd_member_add(args, config)
        elif hasattr(args, 'remove_user') and args.remove_user:
            args.user_id = args.remove_user
            cmd_member_remove(args, config)
        else:
            cmd_members(args, config)
    elif args.command == "secrets":
        cmd_secrets(args, config)
    elif args.command == "get":
        cmd_get(args, config)
    elif args.command == "set":
        cmd_set(args, config)
    elif args.command == "delete":
        cmd_delete(args, config)
    elif args.command == "export":
        cmd_export(args, config)
    elif args.command == "audit":
        cmd_audit(args, config)
    else:
        parser.print_help()
        sys.exit(1)