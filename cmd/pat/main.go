package main

import (
	"bytes"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

type app struct {
	root, python string
	hosts        []string
	runner       func(...string) ([]byte, error)
	mu           sync.Mutex
	busy         bool
	last         string
}

func (a *app) command(args ...string) ([]byte, error) {
	if a.runner != nil {
		return a.runner(args...)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, a.python, append([]string{"-X", "utf8", "-m", "collector"}, args...)...)
	cmd.Dir = a.root
	// Python pipes can default to Windows legacy encodings; HTTP JSON is UTF-8.
	cmd.Env = append(os.Environ(), "PYTHONIOENCODING=utf-8", "PYTHONUTF8=1")
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	out, err := cmd.Output()
	if err != nil {
		return nil, fmt.Errorf("%v: %s", err, stderr.String())
	}
	return out, nil
}
func respond(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(value)
}
func (a *app) handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/api/state", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		out, err := a.command("status")
		if err != nil {
			respond(w, 500, map[string]string{"error": err.Error()})
			return
		}
		sources, err := os.ReadFile(filepath.Join(a.root, "config", "sources.json"))
		if err != nil {
			respond(w, 500, map[string]string{"error": err.Error()})
			return
		}
		a.mu.Lock()
		busy, last := a.busy, a.last
		a.mu.Unlock()
		respond(w, 200, map[string]any{"collection": json.RawMessage(out), "sources": json.RawMessage(sources), "busy": busy, "last_job": last})
	})
	mux.HandleFunc("/api/brief", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		args := []string{"brief"}
		if day := r.URL.Query().Get("day"); day != "" {
			if _, err := time.Parse("2006-01-02", day); err != nil {
				respond(w, 400, map[string]string{"error": "Invalid date"})
				return
			}
			args = append(args, "--day", day)
		}
		out, err := a.command(args...)
		if err != nil {
			respond(w, 500, map[string]string{"error": err.Error()})
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/indicators", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		out, err := a.command("indicators")
		if err != nil {
			respond(w, 500, map[string]string{"error": err.Error()})
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/assessments", func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "GET" {
			out, err := a.command("assessments")
			if err != nil {
				respond(w, 500, map[string]string{"error": err.Error()})
				return
			}
			w.Header().Set("Content-Type", "application/json; charset=utf-8")
			w.Write(out)
			return
		}
		if r.Method != "POST" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		if r.Header.Get("X-PAT-Request") != "local" {
			http.Error(w, "Invalid request", 403)
			return
		}
		a.mu.Lock()
		if a.busy {
			a.mu.Unlock()
			respond(w, 409, map[string]string{"error": "Another job is running"})
			return
		}
		a.busy = true
		a.mu.Unlock()
		defer func() { a.mu.Lock(); a.busy = false; a.mu.Unlock() }()
		r.Body = http.MaxBytesReader(w, r.Body, 100000)
		var content json.RawMessage
		if err := json.NewDecoder(r.Body).Decode(&content); err != nil {
			respond(w, 400, map[string]string{"error": "Invalid assessment request"})
			return
		}
		f, err := os.CreateTemp(filepath.Join(a.root, "data"), "assessment-*.json")
		if err != nil {
			respond(w, 500, map[string]string{"error": "Cannot save request"})
			return
		}
		defer os.Remove(f.Name())
		if _, err = f.Write(content); err != nil {
			f.Close()
			respond(w, 500, map[string]string{"error": "Cannot save request"})
			return
		}
		f.Close()
		out, err := a.command("assess", "--input", f.Name())
		if err != nil {
			respond(w, 400, map[string]string{"error": err.Error()})
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/articles", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		page := r.URL.Query().Get("page")
		if page == "" {
			page = "1"
		}
		scope := r.URL.Query().Get("scope")
		if scope == "" {
			scope = "relevant"
		}
		if scope != "relevant" && scope != "general" && scope != "all" && scope != "maritime" {
			respond(w, 400, map[string]string{"error": "Invalid news scope"})
			return
		}
		out, err := a.command("list", "--query", r.URL.Query().Get("q"), "--page", page, "--scope", scope)
		if err != nil {
			respond(w, 500, map[string]string{"error": err.Error()})
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/job", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		// Custom header plus same-origin browser policy prevents cross-site form submissions.
		if r.Header.Get("X-PAT-Request") != "local" {
			http.Error(w, "Invalid request", 403)
			return
		}
		a.mu.Lock()
		if a.busy {
			a.mu.Unlock()
			respond(w, 409, map[string]string{"error": "A collection job is already running"})
			return
		}
		a.busy = true
		a.mu.Unlock()
		args := []string{"collect"}
		if r.URL.Query().Get("kind") == "indicators" {
			args = []string{"refresh-indicators"}
		}
		var temp string
		if r.URL.Query().Get("kind") == "import" {
			r.Body = http.MaxBytesReader(w, r.Body, 10<<20)
			f, err := os.CreateTemp(filepath.Join(a.root, "data"), "archive-*.jsonl")
			if err != nil {
				a.mu.Lock()
				a.busy = false
				a.mu.Unlock()
				respond(w, 500, map[string]string{"error": err.Error()})
				return
			}
			var b bytes.Buffer
			_, err = b.ReadFrom(r.Body)
			if err == nil {
				_, err = f.Write(b.Bytes())
			}
			f.Close()
			if err != nil {
				os.Remove(f.Name())
				a.mu.Lock()
				a.busy = false
				a.mu.Unlock()
				respond(w, 400, map[string]string{"error": "Invalid archive or file larger than 10 MB"})
				return
			}
			temp = f.Name()
			args = []string{"import", temp}
		}
		go func() {
			if temp != "" {
				defer os.Remove(temp)
			}
			out, err := a.command(args...)
			a.mu.Lock()
			defer a.mu.Unlock()
			a.busy = false
			if err != nil {
				a.last = "Failed: " + err.Error()
			} else {
				a.last = "Completed: " + string(out)
			}
		}()
		respond(w, 202, map[string]string{"status": "started"})
	})
	mux.Handle("/", http.FileServer(http.Dir(filepath.Join(a.root, "web"))))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !a.allowedHost(r.Host) {
			http.Error(w, "Host not allowed", 403)
			return
		}
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'")
		mux.ServeHTTP(w, r)
	})
}
func (a *app) allowedHost(host string) bool {
	if host == "127.0.0.1:8080" || host == "localhost:8080" {
		return true
	}
	name := host
	if parsed, _, err := net.SplitHostPort(host); err == nil {
		name = parsed
	}
	for _, allowed := range a.hosts {
		if strings.EqualFold(name, allowed) {
			return true
		}
	}
	return false
}
func (a *app) scheduledCollection() {
	a.mu.Lock()
	if a.busy {
		a.mu.Unlock()
		return
	}
	a.busy = true
	a.mu.Unlock()
	out, err := a.command("collect")
	indicators, indicatorError := a.command("refresh-indicators")
	if indicatorError != nil {
		out = append(out, []byte(" Indicators: failed; see market panel.")...)
	} else {
		out = append(out, indicators...)
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	a.busy = false
	if err != nil {
		a.last = "Failed: " + err.Error()
	} else {
		a.last = "Completed: " + string(out)
	}
}
func main() {
	root := flag.String("root", ".", "Project directory")
	python := flag.String("python", "python3", "Python executable")
	listen := flag.String("listen", "127.0.0.1:8080", "Listen address; external binding requires protected reverse proxy")
	hosts := flag.String("hosts", os.Getenv("PAT_ALLOWED_HOSTS"), "Comma-separated public hostnames")
	interval := flag.Duration("collect-interval", 0, "Scheduled collection interval; 0 disables")
	flag.Parse()
	absolute, err := filepath.Abs(*root)
	if err != nil {
		log.Fatal(err)
	}
	os.MkdirAll(filepath.Join(absolute, "data"), 0700)
	a := &app{root: absolute, python: *python, last: "No collection job started", hosts: strings.Split(*hosts, ",")}
	if _, err := os.Stat(filepath.Join(absolute, "data", "news.sqlite3")); os.IsNotExist(err) {
		seed := filepath.Join(absolute, "seed", "collected-news.jsonl")
		if _, err := os.Stat(seed); err == nil {
			if _, err := a.command("import", seed); err != nil {
				log.Fatal("Initial data import failed: ", err)
			}
		}
	}
	if *interval > 0 {
		go func() {
			ticker := time.NewTicker(*interval)
			defer ticker.Stop()
			for range ticker.C {
				a.scheduledCollection()
			}
		}()
	}
	log.Printf("PAT Intelligence listening on %s", *listen)
	log.Fatal((&http.Server{Addr: *listen, Handler: a.handler(), ReadHeaderTimeout: 5 * time.Second}).ListenAndServe())
}
