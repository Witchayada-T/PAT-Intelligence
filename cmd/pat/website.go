package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
)

// The public listener never dispatches to the local application or its APIs.
type website struct {
	origin    string
	host      string
	publishMu sync.Mutex
}

func newWebsite(origin string) (*website, error) {
	origin = strings.TrimSuffix(origin, "/")
	if origin == "" {
		return &website{}, nil
	}
	u, err := url.Parse(origin)
	if err != nil || u.Host == "" || u.User != nil || u.Path != "" || u.RawQuery != "" || u.Fragment != "" ||
		(u.Scheme != "https" && !(u.Scheme == "http" && localListenAddress(u.Host))) {
		return nil, fmt.Errorf("PAT_PUBLIC_URL must be an HTTPS origin or a loopback test URL")
	}
	return &website{host: u.Host, origin: origin}, nil
}

func (s *website) handler(root string) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Referrer-Policy", "same-origin")
		if r.URL.Path == "/healthz" && r.Method == "GET" {
			w.WriteHeader(200)
			return
		}
		if s.host != "" && !strings.EqualFold(r.Host, s.host) {
			http.Error(w, "Host not allowed", 403)
			return
		}
		if r.Method != "GET" && r.Method != "HEAD" {
			w.Header().Set("Allow", "GET, HEAD")
			http.Error(w, "Read only", http.StatusMethodNotAllowed)
			return
		}
		path := r.URL.Path

		switch path {
		case "/archive.js":
			code, err := os.ReadFile(filepath.Join(root, "dist", "website", "archive.js"))
			news, readErr := publishedLinks(root)
			if err != nil || readErr != nil {
				http.Error(w, "Unable to load public news", 500)
				return
			}
			w.Header().Set("Content-Type", "text/javascript; charset=utf-8")
			w.Write(code)
			fmt.Fprintf(w, "archive.news = %s;\n", news)
			return
		case "/favicon.ico":
			w.WriteHeader(204)
			return
		case "/", "/index.html", "/news.html", "/master-prompt.html", "/site.css", "/site.js", "/highlights.js", "/highlights.css", "/mark.svg", "/harbor.svg", "/apple-touch-icon-152x152.png", "/apple-touch-icon-167x167.png", "/apple-touch-icon.png":
			if path == "/" {
				path = "/index.html"
			}
			http.ServeFile(w, r, filepath.Join(root, "dist", "website", path))
			return
		}
		http.NotFound(w, r)
	})
}

func publishedLinks(root string) ([]byte, error) {
	data, err := os.ReadFile(filepath.Join(root, "data", "public-links.json"))
	if errors.Is(err, os.ErrNotExist) {
		data, err = os.ReadFile(filepath.Join(root, "dist", "website", "news.json"))
	}
	if err == nil && !json.Valid(data) {
		return nil, fmt.Errorf("invalid news snapshot")
	}
	return data, err
}

func (a *app) publicLinks(w http.ResponseWriter, r *http.Request) {
	var data []byte
	var err error
	switch r.Method {
	case "GET":
		data, err = publishedLinks(a.root)
	case "POST":
		var req map[string]any
		if r.Header.Get("X-PAT-Request") != "local" || json.NewDecoder(http.MaxBytesReader(w, r.Body, 8192)).Decode(&req) != nil || req == nil {
			respond(w, 400, map[string]string{"error": "Invalid request"})
			return
		}
		a.site.publishMu.Lock()
		defer a.site.publishMu.Unlock()
		data, err = a.jsonCommand("publication", req)
	default:
		http.Error(w, "Method not allowed", 405)
		return
	}
	if err != nil {
		respond(w, 400, map[string]string{"error": "ตรวจสอบแหล่งข่าว ลิงก์ และคำอธิบาย อนุญาตเฉพาะเว็บไซต์ในรายชื่อที่กำหนด"})
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Write(data)
}
