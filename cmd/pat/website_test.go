package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
)

func TestWebsiteConfiguration(t *testing.T) {
	for _, origin := range []string{"http://public.example", "https://user:password@site.example", "https://site.example/path"} {
		if _, err := newWebsite(origin); err == nil {
			t.Fatalf("accepted %s", origin)
		}
	}
	for _, origin := range []string{"", "http://127.0.0.1:3000", "https://site.example"} {
		if _, err := newWebsite(origin); err != nil {
			t.Fatal(err)
		}
	}
}

func TestWebsitePublicOnly(t *testing.T) {
	root := t.TempDir()
	for path, content := range map[string]string{
		"dist/website/index.html": "public", "dist/website/master-prompt.html": "prompt",
		"dist/website/archive.js": "const archive = {};", "dist/website/news.json": "[]",
		"web/index.html": "reviewer", "data/news.sqlite3": "private",
	} {
		dest := filepath.Join(root, path)
		if err := os.MkdirAll(filepath.Dir(dest), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(dest, []byte(content), 0600); err != nil {
			t.Fatal(err)
		}
	}
	a := &app{root: root, site: &website{}}
	public := a.handler()
	local := a.localHandler()
	request := func(handler http.Handler, method, path, addr string, want int) string {
		t.Helper()
		req := httptest.NewRequest(method, "http://localhost"+path, nil)
		req.RemoteAddr = addr
		req.Header.Set("X-PAT-Request", "local")
		res := httptest.NewRecorder()
		handler.ServeHTTP(res, req)
		if res.Code != want || res.Header().Get("Set-Cookie") != "" || res.Header().Get("WWW-Authenticate") != "" {
			t.Fatalf("%s %s returned %d, headers %v", method, path, res.Code, res.Header())
		}
		return res.Body.String()
	}
	const remote = "192.0.2.4:4345"
	const loopback = "127.0.0.1:4345"
	for _, path := range []string{"/", "/master-prompt.html", "/archive.js", "/healthz"} {
		request(public, "GET", path, remote, 200)
	}
	for _, path := range []string{"/review", "/logout", "/api/auth/status", "/api/state", "/api/articles", "/api/support/file?id=1", "/data/news.sqlite3", "/api/public-links", "/app.js"} {
		request(public, "GET", path, remote, 404)
		request(public, "GET", path, loopback, 404)
	}
	for _, path := range []string{"/review", "/logout", "/api/job", "/api/public-links", "/api/assistant", "/api/support/upload", "/api/shutdown"} {
		request(public, "POST", path, remote, 405)
	}
	request(local, "GET", "/api/public-links", remote, 403)
	request(local, "GET", "/api/public-links", loopback, 200)
	if request(local, "GET", "/", loopback, 200) != "reviewer" {
		t.Fatal("local dashboard unavailable")
	}
	request(local, "POST", "/api/shutdown", loopback, 403)
}
