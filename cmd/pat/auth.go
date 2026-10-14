package main

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"net"
	"net/http"
	"os"
	"strings"
	"time"
)

type identity struct {
	ID       int    `json:"id"`
	Username string `json:"username"`
	Role     string `json:"role"`
}
type session struct {
	User    identity
	Expires time.Time
}
type identityKey struct{}

func userOf(r *http.Request) identity { u, _ := r.Context().Value(identityKey{}).(identity); return u }
func sessionKey(value string) string {
	h := sha256.Sum256([]byte(value))
	return hex.EncodeToString(h[:])
}
func localHost(r *http.Request) bool {
	host := r.Host
	if h, _, e := net.SplitHostPort(host); e == nil {
		host = h
	}
	return host == "localhost" || host == "127.0.0.1" || host == "[::1]" || host == "::1"
}
func localRequest(r *http.Request) bool {
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return false
	}
	return net.ParseIP(strings.Trim(host, "[]")).IsLoopback()
}
func (a *app) startSession(w http.ResponseWriter, r *http.Request, u identity) error {
	var raw [32]byte
	if _, err := rand.Read(raw[:]); err != nil {
		return err
	}
	token := hex.EncodeToString(raw[:])
	expires := time.Now().Add(12 * time.Hour)
	a.mu.Lock()
	if a.sessions == nil {
		a.sessions = map[string]session{}
	}
	for k, s := range a.sessions {
		if s.Expires.Before(time.Now()) {
			delete(a.sessions, k)
		}
	}
	a.sessions[sessionKey(token)] = session{u, expires}
	a.mu.Unlock()
	http.SetCookie(w, &http.Cookie{Name: "pat_session", Value: token, Path: "/", HttpOnly: true, Secure: !localHost(r), SameSite: http.SameSiteStrictMode, MaxAge: 12 * 3600, Expires: expires})
	return nil
}
func (a *app) invalidateSessions(id int) {
	a.mu.Lock()
	defer a.mu.Unlock()
	for k, s := range a.sessions {
		if s.User.ID == id {
			delete(a.sessions, k)
		}
	}
}
func (a *app) authenticate(r *http.Request) (identity, bool) {
	if !a.authEnabled {
		return identity{0, "ผู้ตรวจทานในเครื่อง", "admin"}, true
	}
	c, err := r.Cookie("pat_session")
	if err != nil || len(c.Value) != 64 {
		return identity{}, false
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	s, ok := a.sessions[sessionKey(c.Value)]
	if !ok || time.Now().After(s.Expires) {
		delete(a.sessions, sessionKey(c.Value))
		return identity{}, false
	}
	return s.User, true
}
func (a *app) authRoutes(mux *http.ServeMux) {
	if !a.authEnabled {
		mux.HandleFunc("/api/auth/status", func(w http.ResponseWriter, r *http.Request) {
			if r.Method != "GET" {
				respond(w, 405, map[string]string{"error": "Method not allowed"})
				return
			}
			respond(w, 200, map[string]any{
				"authenticated":   true,
				"user":            identity{0, "ผู้ตรวจทานในเครื่อง", "admin"},
				"demo":            true,
				"setup_needed":    false,
				"setup_available": false,
			})
		})
		mux.HandleFunc("/api/auth/", func(w http.ResponseWriter, r *http.Request) { http.NotFound(w, r) })
		mux.HandleFunc("/api/accounts", func(w http.ResponseWriter, r *http.Request) { http.NotFound(w, r) })
		return
	}
	mux.HandleFunc("/api/auth/status", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			respond(w, 405, map[string]string{"error": "Method not allowed"})
			return
		}
		u, ok := a.authenticate(r)
		setupNeeded := false
		if a.authEnabled {
			if out, e := a.jsonCommand("auth", map[string]string{"action": "status"}); e == nil {
				var s struct {
					SetupNeeded bool `json:"setup_needed"`
				}
				if json.Unmarshal(out, &s) == nil {
					setupNeeded = s.SetupNeeded
				}
			}
		}
		setupAvailable := setupNeeded && (localRequest(r) || len(os.Getenv("PAT_ADMIN_SETUP_TOKEN")) >= 32)
		respond(w, 200, map[string]any{"authenticated": ok, "user": u, "demo": !a.authEnabled, "setup_needed": setupNeeded, "setup_available": setupAvailable})
	})
	mux.HandleFunc("/api/auth/setup", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" {
			respond(w, 403, map[string]string{"error": "Invalid request"})
			return
		}
		var req struct {
			Username string `json:"username"`
			Password string `json:"password"`
			Token    string `json:"setup_token"`
		}
		r.Body = http.MaxBytesReader(w, r.Body, 8192)
		if json.NewDecoder(r.Body).Decode(&req) != nil {
			respond(w, 400, map[string]string{"error": "Invalid setup request"})
			return
		}
		if !localRequest(r) {
			expected := os.Getenv("PAT_ADMIN_SETUP_TOKEN")
			wanted := sha256.Sum256([]byte(expected))
			got := sha256.Sum256([]byte(req.Token))
			if len(expected) < 32 || subtle.ConstantTimeCompare(wanted[:], got[:]) != 1 {
				respond(w, 403, map[string]string{"error": "Hosting setup token required"})
				return
			}
		}
		out, err := a.jsonCommand("auth", map[string]string{"action": "bootstrap", "username": req.Username, "password": req.Password})
		if err != nil {
			respond(w, 400, map[string]string{"error": "Setup failed; administrator may already exist, or username/password is invalid"})
			return
		}
		var u identity
		if json.Unmarshal(out, &u) != nil || u.Role != "admin" || u.ID <= 0 {
			respond(w, 500, map[string]string{"error": "Invalid setup response"})
			return
		}
		if a.startSession(w, r, u) != nil {
			respond(w, 500, map[string]string{"error": "Cannot create session"})
			return
		}
		respond(w, 200, u)
	})
	mux.HandleFunc("/api/auth/login", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" {
			respond(w, 405, map[string]string{"error": "Method not allowed"})
			return
		}
		if r.Header.Get("X-PAT-Request") != "local" {
			respond(w, 403, map[string]string{"error": "Invalid request"})
			return
		}
		var req struct {
			Username string `json:"username"`
			Password string `json:"password"`
		}
		r.Body = http.MaxBytesReader(w, r.Body, 8192)
		if json.NewDecoder(r.Body).Decode(&req) != nil || len(req.Password) > 200 {
			respond(w, 400, map[string]string{"error": "Invalid login"})
			return
		}
		out, err := a.jsonCommand("auth", map[string]string{"action": "login", "username": req.Username, "password": req.Password})
		if err != nil {
			respond(w, 401, map[string]string{"error": "Sign-in failed; check credentials or wait before trying again"})
			return
		}
		var u identity
		if json.Unmarshal(out, &u) != nil || u.ID <= 0 {
			respond(w, 500, map[string]string{"error": "Invalid authentication response"})
			return
		}
		if a.startSession(w, r, u) != nil {
			respond(w, 500, map[string]string{"error": "Cannot create session"})
			return
		}
		respond(w, 200, u)
	})
	mux.HandleFunc("/api/auth/logout", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" {
			respond(w, 403, map[string]string{"error": "Invalid request"})
			return
		}
		if c, e := r.Cookie("pat_session"); e == nil {
			a.mu.Lock()
			delete(a.sessions, sessionKey(c.Value))
			a.mu.Unlock()
		}
		http.SetCookie(w, &http.Cookie{Name: "pat_session", Value: "", Path: "/", HttpOnly: true, Secure: !localHost(r), SameSite: http.SameSiteStrictMode, MaxAge: -1})
		respond(w, 200, map[string]bool{"logged_out": true})
	})
	mux.HandleFunc("/api/accounts", func(w http.ResponseWriter, r *http.Request) {
		u := userOf(r)
		if u.Role != "admin" {
			respond(w, 403, map[string]string{"error": "Administrator access required"})
			return
		}
		req := map[string]any{"action": "list"}
		if r.Method == "POST" {
			if r.Header.Get("X-PAT-Request") != "local" {
				respond(w, 403, map[string]string{"error": "Invalid request"})
				return
			}
			r.Body = http.MaxBytesReader(w, r.Body, 8192)
			if json.NewDecoder(r.Body).Decode(&req) != nil || req == nil {
				respond(w, 400, map[string]string{"error": "Invalid request"})
				return
			}
			if req["action"] != "create" && req["action"] != "change" {
				respond(w, 400, map[string]string{"error": "Invalid account action"})
				return
			}
			req["_actor_id"] = u.ID
		} else if r.Method != "GET" {
			respond(w, 405, map[string]string{"error": "Method not allowed"})
			return
		}
		out, err := a.jsonCommand("auth", req)
		if err != nil {
			respond(w, 400, map[string]string{"error": err.Error()})
			return
		}
		if req["action"] == "change" {
			if id, ok := req["id"].(float64); ok {
				a.invalidateSessions(int(id))
			}
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/auth/password", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" {
			respond(w, 403, map[string]string{"error": "Invalid request"})
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, 8192)
		req := map[string]any{}
		if json.NewDecoder(r.Body).Decode(&req) != nil || req == nil {
			respond(w, 400, map[string]string{"error": "Invalid request"})
			return
		}
		req["action"] = "password"
		req["_actor_id"] = userOf(r).ID
		out, err := a.jsonCommand("auth", req)
		if err != nil {
			respond(w, 400, map[string]string{"error": "Password change failed; check current password and use 12+ characters"})
			return
		}
		a.invalidateSessions(userOf(r).ID)
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
}
func (a *app) protected(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		path := r.URL.Path
		if !strings.HasPrefix(path, "/api/") || path == "/api/auth/status" || path == "/api/auth/login" || path == "/api/auth/setup" {
			next.ServeHTTP(w, r)
			return
		}
		u, ok := a.authenticate(r)
		if !ok {
			respond(w, 401, map[string]string{"error": "Please sign in"})
			return
		}
		if u.Role != "admin" {
			allowed := r.Method == "GET" && (path == "/api/articles" || path == "/api/brief" || path == "/api/indicators" || path == "/api/state" || path == "/api/usage" || path == "/api/guide" || path == "/api/user-guide" || path == "/api/support/file" || path == "/api/actions")
			allowed = allowed || (r.Method == "POST" && (path == "/api/assistant" || path == "/api/economy" || path == "/api/auth/logout" || path == "/api/auth/password" || path == "/api/actions"))
			if !allowed {
				respond(w, 403, map[string]string{"error": "Administrator access required"})
				return
			}
		}
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), identityKey{}, u)))
	})
}
