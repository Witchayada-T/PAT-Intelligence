package main

import (
	"context"
	"net"
	"net/http"
	"strings"
)

// The Windows edition is a single-user local application. It has no account,
// password, administrator setup or sign-in flow.
type identity struct {
	ID       int    `json:"id"`
	Username string `json:"username"`
	Role     string `json:"role"`
}

type identityKey struct{}

var localReviewer = identity{ID: 0, Username: "ผู้ตรวจทานในเครื่อง", Role: "reviewer"}

func userOf(r *http.Request) identity {
	u, ok := r.Context().Value(identityKey{}).(identity)
	if !ok {
		return localReviewer
	}
	return u
}

func localRequest(r *http.Request) bool {
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return false
	}
	return net.ParseIP(strings.Trim(host, "[]")).IsLoopback()
}

func (a *app) authRoutes(mux *http.ServeMux) {
	mux.HandleFunc("/api/auth/status", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			respond(w, http.StatusMethodNotAllowed, map[string]string{"error": "Method not allowed"})
			return
		}
		publicURL := ""
		if a.site != nil {
			publicURL = a.site.origin
		}
		respond(w, http.StatusOK, map[string]any{
			"public_url":      publicURL,
			"authenticated":   true,
			"user":            userOf(r),
			"local_mode":      a.site == nil,
			"setup_needed":    false,
			"setup_available": false,
		})
	})
	// Old account URLs remain unavailable so an older bookmark or cached page
	// can never start a setup or sign-in process.
	mux.HandleFunc("/api/auth/", func(w http.ResponseWriter, r *http.Request) { http.NotFound(w, r) })
	mux.HandleFunc("/api/accounts", func(w http.ResponseWriter, r *http.Request) { http.NotFound(w, r) })
}

func (a *app) protected(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store, max-age=0")
		user := localReviewer
		if a.site != nil {
			user.Username = "ผู้ตรวจทานเว็บไซต์"
		}
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), identityKey{}, user)))
	})
}
