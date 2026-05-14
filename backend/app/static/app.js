// Vaulty Auth & API Client
window.VaultyAuth = {
    _user: null,
    _accessToken: localStorage.getItem('vaulty_access_token'),
    _refreshToken: localStorage.getItem('vaulty_refresh_token'),

    isLoggedIn() {
        return !!this._accessToken;
    },

    getUser() {
        return this._user;
    },

    async fetchUser() {
        if (!this._accessToken) return null;
        try {
            const res = await fetch('/api/v1/auth/me', {
                headers: { 'Authorization': `Bearer ${this._accessToken}` }
            });
            if (res.ok) {
                this._user = await res.json();
                return this._user;
            } else {
                this.clear();
            }
        } catch (e) {
            console.error('Failed to fetch user', e);
        }
        return null;
    },

    async login(email, password) {
        const res = await fetch('/api/v1/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Login failed');
        }
        const data = await res.json();
        this.setTokens(data.access_token, data.refresh_token);
        await this.fetchUser();
        window.dispatchEvent(new Event('auth-changed'));
    },

    async register(email, username, password) {
        const res = await fetch('/api/v1/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, username, password })
        });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Registration failed');
        }
        const data = await res.json();
        this.setTokens(data.access_token, data.refresh_token);
        await this.fetchUser();
        window.dispatchEvent(new Event('auth-changed'));
    },

    async refreshAccessToken() {
        if (!this._refreshToken) return false;
        try {
            const res = await fetch('/api/v1/auth/refresh', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh_token: this._refreshToken })
            });
            if (res.ok) {
                const data = await res.json();
                this.setTokens(data.access_token, data.refresh_token);
                return true;
            } else {
                this.clear();
            }
        } catch (e) {
            console.error('Token refresh failed', e);
        }
        return false;
    },

    async logout() {
        if (this._accessToken) {
            await fetch('/api/v1/auth/logout', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this._accessToken}` }
            }).catch(() => {});
        }
        this.clear();
        window.dispatchEvent(new Event('auth-changed'));
    },

    setTokens(access, refresh) {
        this._accessToken = access;
        this._refreshToken = refresh;
        localStorage.setItem('vaulty_access_token', access);
        localStorage.setItem('vaulty_refresh_token', refresh);
    },

    clear() {
        this._accessToken = null;
        this._refreshToken = null;
        this._user = null;
        localStorage.removeItem('vaulty_access_token');
        localStorage.removeItem('vaulty_refresh_token');
    }
};

window.VaultyAPI = {
    async request(method, path, body = null) {
        let token = window.VaultyAuth._accessToken;
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;

        let res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : null });

        if (res.status === 401 && window.VaultyAuth._refreshToken) {
            const refreshed = await window.VaultyAuth.refreshAccessToken();
            if (refreshed) {
                token = window.VaultyAuth._accessToken;
                headers['Authorization'] = `Bearer ${token}`;
                res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : null });
            }
        }
        return res;
    },
    get(path) { return this.request('GET', path); },
    post(path, body) { return this.request('POST', path, body); },
    put(path, body) { return this.request('PUT', path, body); },
    delete(path) { return this.request('DELETE', path); }
};

// Initialise auth on page load
(async () => {
    if (window.VaultyAuth.isLoggedIn()) {
        await window.VaultyAuth.fetchUser();
        window.dispatchEvent(new Event('auth-changed'));
    }
})();