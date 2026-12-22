package main

import (
	"bytes"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"html"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"time"
)

type app struct {
	site         *website
	syncMu       sync.Mutex
	root, python string
	runner       func(...string) ([]byte, error)
	mu           sync.Mutex
	busy         bool
	last         string
	jobKind      string
	jobStarted   time.Time
	shutdown     chan struct{}
}

const appVersion = "2026.12.22.5"

func (a *app) command(args ...string) ([]byte, error) {
	if a.runner != nil {
		return a.runner(args...)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, a.python, append([]string{"-X", "utf8", "-m", "collector"}, args...)...)
	hideProcess(cmd)
	cmd.Dir = a.root
	// Python pipes can default to Windows legacy encodings; HTTP JSON is UTF-8.
	cmd.Env = append(os.Environ(), "PYTHONIOENCODING=utf-8", "PYTHONUTF8=1")
	cmd.Env = append(cmd.Env, "PAT_LOCAL_REVIEWER=1")
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	out, err := cmd.Output()
	if err != nil {
		return out, fmt.Errorf("%v: %s", err, stderr.String())
	}
	return out, nil
}
func respond(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(value)
}
func publicError(err error) string {
	if err == nil {
		return ""
	}
	message := err.Error()
	lower := strings.ToLower(message)
	if strings.Contains(lower, "database is locked") || strings.Contains(lower, "database table is locked") {
		return "ฐานข้อมูลกำลังอัปเดต กรุณารอสักครู่แล้วลองใหม่"
	}
	if strings.Contains(lower, "traceback") || strings.Contains(lower, "exit status") || strings.Contains(lower, `file "`) {
		return "งานภายในไม่สำเร็จ กรุณาลองอีกครั้ง หากยังพบปัญหาให้เปิด background\\data\\pat-intelligence.log"
	}
	return message
}
func reportError(w http.ResponseWriter, status int, err error) {
	log.Printf("Request failed: %v", err)
	respond(w, status, map[string]string{"error": publicError(err)})
}
func publicJobResult(err error, out []byte) string {
	result := "ไม่สำเร็จ: " + publicError(err)
	clean := bytes.TrimSpace(out)
	if json.Valid(clean) {
		result += "\n" + string(clean)
	}
	return result
}
func (a *app) jsonCommand(command string, request any) ([]byte, error) {
	body, err := json.Marshal(request)
	if err != nil {
		return nil, err
	}
	f, err := os.CreateTemp(filepath.Join(a.root, "data"), "request-*.json")
	if err != nil {
		return nil, err
	}
	defer os.Remove(f.Name())
	if _, err = f.Write(body); err != nil {
		f.Close()
		return nil, err
	}
	f.Close()
	return a.command(command, "--input", f.Name())
}
func (a *app) handler() http.Handler {
	if a.site != nil {
		return withHeaders(a.site.handler(a.root))
	}
	return a.localHandler()
}

// Optional website publishing controls use the same machine-only boundary as desktop.
func (a *app) localHandler() http.Handler {
	mux := http.NewServeMux()
	a.authRoutes(mux)
	if a.site == nil {
		mux.HandleFunc("/api/site-sync", a.siteSync)
	}
	if a.site != nil {
		mux.HandleFunc("/api/public-links", a.publicLinks)
	}
	mux.HandleFunc("/api/app-info", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			respond(w, http.StatusMethodNotAllowed, map[string]string{"error": "Method not allowed"})
			return
		}
		mode := "local-reviewer"
		if a.site != nil {
			mode = "website-reviewer"
		}
		respond(w, http.StatusOK, map[string]any{"name": "PAT Intelligence", "version": appVersion, "mode": mode})
	})
	mux.HandleFunc("/api/state", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		out, err := a.command("status")
		if err != nil {
			reportError(w, 500, err)
			return
		}
		sources, err := os.ReadFile(filepath.Join(a.root, "config", "sources.json"))
		if err != nil {
			reportError(w, 500, err)
			return
		}
		a.mu.Lock()
		busy, last, jobKind, jobStarted := a.busy, a.last, a.jobKind, a.jobStarted
		a.mu.Unlock()
		started := ""
		if !jobStarted.IsZero() {
			started = jobStarted.UTC().Format(time.RFC3339Nano)
		}
		respond(w, 200, map[string]any{"collection": json.RawMessage(out), "sources": json.RawMessage(sources), "busy": busy, "last_job": last, "job_kind": jobKind, "job_started_at": started})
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
		period := r.URL.Query().Get("period")
		if period == "" {
			period = "active"
		}
		port := r.URL.Query().Get("port")
		if port == "" {
			port = "all"
		}
		validPeriod := map[string]bool{"active": true, "24h": true, "7d": true, "30d": true, "year": true}
		validPort := map[string]bool{"all": true, "laem_chabang": true, "bangkok": true, "regional": true}
		if !validPeriod[period] || !validPort[port] {
			respond(w, 400, map[string]string{"error": "Invalid dashboard filter"})
			return
		}
		args = append(args, "--period", period, "--port", port)
		out, err := a.command(args...)
		if err != nil {
			reportError(w, 500, err)
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/actions", func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "GET" {
			out, err := a.jsonCommand("actions", map[string]string{"action": "list"})
			if err != nil {
				reportError(w, 500, err)
				return
			}
			w.Header().Set("Content-Type", "application/json; charset=utf-8")
			w.Write(out)
			return
		}
		if r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" {
			respond(w, 403, map[string]string{"error": "Invalid request"})
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, 100000)
		var req map[string]any
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil || req == nil {
			respond(w, 400, map[string]string{"error": "Invalid action request"})
			return
		}
		u := userOf(r)
		req["_actor_id"] = u.ID
		req["_admin"] = true
		out, err := a.jsonCommand("actions", req)
		if err != nil {
			reportError(w, 400, err)
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/support", func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "GET" {
			out, err := a.jsonCommand("support", map[string]string{"action": "list"})
			if err != nil {
				reportError(w, 500, err)
				return
			}
			w.Header().Set("Content-Type", "application/json; charset=utf-8")
			w.Write(out)
			return
		}
		if r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" {
			http.Error(w, "Invalid request", 403)
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, 100000)
		var req map[string]any
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil || req == nil {
			respond(w, 400, map[string]string{"error": "Invalid data"})
			return
		}
		req["action"] = "metric"
		req["reviewer"] = userOf(r).Username
		out, err := a.jsonCommand("support", req)
		if err != nil {
			reportError(w, 400, err)
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/support/upload", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" {
			http.Error(w, "Invalid request", 403)
			return
		}
		kind := r.URL.Query().Get("kind")
		if kind != "pdf" && kind != "xlsx" && kind != "csv" {
			respond(w, 400, map[string]string{"error": "PDF, XLSX or CSV required"})
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, 10000000)
		var b bytes.Buffer
		if _, err := b.ReadFrom(r.Body); err != nil {
			respond(w, 400, map[string]string{"error": "File exceeds 10 MB"})
			return
		}
		f, err := os.CreateTemp(filepath.Join(a.root, "data"), "upload-*."+kind)
		if err != nil {
			respond(w, 500, map[string]string{"error": "Cannot save upload"})
			return
		}
		defer os.Remove(f.Name())
		f.Write(b.Bytes())
		f.Close()
		out, err := a.jsonCommand("support", map[string]string{"action": "import", "path": f.Name(), "kind": kind, "name": r.URL.Query().Get("name")})
		if err != nil {
			reportError(w, 400, err)
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/support/file", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			http.Error(w, "Method not allowed", 405)
			return
		}
		out, err := a.jsonCommand("support", map[string]any{"action": "file", "id": r.URL.Query().Get("id"), "_verified_only": false})
		if err != nil {
			http.Error(w, "Document not found", 404)
			return
		}
		var doc struct{ Path, Kind string }
		if json.Unmarshal(out, &doc) != nil {
			http.Error(w, "Invalid document", 500)
			return
		}
		path := doc.Path
		if !filepath.IsAbs(path) {
			path = filepath.Join(a.root, path)
		}
		relative, err := filepath.Rel(filepath.Join(a.root, "data", "support"), path)
		if err != nil || strings.HasPrefix(relative, "..") {
			http.Error(w, "Invalid document", 403)
			return
		}
		w.Header().Set("Content-Disposition", "attachment; filename=support."+doc.Kind)
		http.ServeFile(w, r, path)
	})
	for _, command := range []string{"economy", "assistant"} {
		command := command
		mux.HandleFunc("/api/"+command, func(w http.ResponseWriter, r *http.Request) {
			if r.Method != "POST" {
				respond(w, 405, map[string]string{"error": "Method not allowed"})
				return
			}
			if r.Header.Get("X-PAT-Request") != "local" {
				respond(w, 403, map[string]string{"error": "Invalid request"})
				return
			}
			r.Body = http.MaxBytesReader(w, r.Body, 100000)
			var req map[string]any
			if err := json.NewDecoder(r.Body).Decode(&req); err != nil || req == nil {
				respond(w, 400, map[string]string{"error": "Invalid request"})
				return
			}
			if command == "assistant" && req["action"] == "annual_prompt" && (a.site != nil || !localRequest(r)) {
				http.NotFound(w, r)
				return
			}
			u := userOf(r)
			req["_user_id"] = u.ID
			req["_reviewer"] = u.Username
			req["_admin"] = true
			out, err := a.jsonCommand(command, req)
			if err != nil {
				reportError(w, 400, err)
				return
			}
			w.Header().Set("Content-Type", "application/json; charset=utf-8")
			w.Write(out)
		})
	}
	mux.HandleFunc("/api/usage", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			respond(w, 405, map[string]string{"error": "Method not allowed"})
			return
		}
		args := []string{"usage"}
		out, err := a.command(args...)
		if err != nil {
			reportError(w, 500, err)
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
			reportError(w, 500, err)
			return
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Write(out)
	})
	mux.HandleFunc("/api/assessments", func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "GET" {
			out, err := a.command("assessments")
			if err != nil {
				reportError(w, 500, err)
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
		a.jobKind = "analysis"
		a.jobStarted = time.Now()
		a.mu.Unlock()
		defer func() { a.mu.Lock(); a.busy = false; a.jobKind = ""; a.mu.Unlock() }()
		r.Body = http.MaxBytesReader(w, r.Body, 100000)
		var req map[string]any
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil || req == nil {
			respond(w, 400, map[string]string{"error": "Invalid assessment request"})
			return
		}
		req["_user_id"] = userOf(r).ID
		req["reviewer"] = userOf(r).Username
		out, err := a.jsonCommand("assess", req)
		if err != nil {
			reportError(w, 400, err)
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
		catalog := r.URL.Query().Get("catalog")
		if catalog == "" {
			catalog = "pat_maritime_logistics"
		}
		if catalog != "pat_maritime_logistics" && catalog != "energy_costs" && catalog != "thai_economy" && catalog != "global_economy" && catalog != "economy_unspecified" && catalog != "policy_announcements" && catalog != "all" {
			respond(w, 400, map[string]string{"error": "Invalid news catalog"})
			return
		}
		out, err := a.command("list", "--query", r.URL.Query().Get("q"), "--page", page, "--catalog", catalog)
		if err != nil {
			reportError(w, 500, err)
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
		jobKind := r.URL.Query().Get("kind")
		if jobKind == "" {
			jobKind = "collect"
		}
		a.mu.Lock()
		if a.busy {
			a.mu.Unlock()
			respond(w, 409, map[string]string{"error": "A collection job is already running"})
			return
		}
		a.busy = true
		a.jobKind = jobKind
		a.jobStarted = time.Now()
		a.mu.Unlock()
		args := []string{"collect"}
		depth := r.URL.Query().Get("depth")
		if depth == "" {
			depth = "standard"
		}
		if depth != "overview" && depth != "standard" && depth != "detailed" && depth != "all" {
			a.mu.Lock()
			a.busy = false
			a.jobKind = ""
			a.mu.Unlock()
			respond(w, 400, map[string]string{"error": "Invalid collection depth"})
			return
		}
		args = append(args, "--depth", depth)
		if r.URL.Query().Get("kind") == "economy" {
			args = []string{"collect", "--modules", "global_economy", "--depth", depth}
		}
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
				a.jobKind = ""
				a.mu.Unlock()
				reportError(w, 500, err)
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
				a.jobKind = ""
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
			if a.site == nil && args[0] == "collect" {
				a.syncAfterCollection()
			}
			a.mu.Lock()
			defer a.mu.Unlock()
			a.busy = false
			a.jobKind = ""
			if err != nil {
				log.Printf("Background job failed: %v; output: %s", err, out)
				a.last = publicJobResult(err, out)
			} else {
				a.last = "Completed: " + string(out)
			}
		}()
		respond(w, 202, map[string]string{"status": "started"})
	})
	mux.HandleFunc("/api/user-guide", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			respond(w, 405, map[string]string{"error": "Method not allowed"})
			return
		}
		name := "PAT-User-Guide.html"
		if r.URL.Query().Get("format") == "pdf" {
			name = "PAT-User-Guide.pdf"
			w.Header().Set("Content-Disposition", "attachment; filename="+name)
		} else {
			w.Header().Set("Content-Disposition", "inline; filename="+name)
			w.Header().Set("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'")
		}
		http.ServeFile(w, r, filepath.Join(a.root, "docs", name))
	})
	mux.HandleFunc("/api/shutdown", func(w http.ResponseWriter, r *http.Request) {
		if a.site != nil || r.Method != "POST" || r.Header.Get("X-PAT-Request") != "local" || !localRequest(r) {
			respond(w, 403, map[string]string{"error": "Invalid local shutdown request"})
			return
		}
		respond(w, 202, map[string]bool{"stopping": true})
		if a.shutdown != nil {
			go func() {
				time.Sleep(150 * time.Millisecond)
				select {
				case a.shutdown <- struct{}{}:
				default:
				}
			}()
		}
	})
	mux.Handle("/", http.FileServer(http.Dir(filepath.Join(a.root, "web"))))
	handler := a.protected(mux)
	return withHeaders(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !a.allowedHost(r.Host) || (a.site != nil && !localRequest(r)) {
			http.Error(w, "Host not allowed", 403)
			return
		}
		handler.ServeHTTP(w, r)
	}))
}

func withHeaders(handler http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self' https://pat-intelligence.basicscarf512.chatgpt.site; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
		handler.ServeHTTP(w, r)
	})
}
func (a *app) allowedHost(host string) bool {
	name := host
	if parsed, _, err := net.SplitHostPort(host); err == nil {
		name = parsed
	}
	name = strings.Trim(name, "[]")
	if strings.EqualFold(name, "localhost") || net.ParseIP(name).IsLoopback() {
		return true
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
	a.jobKind = "collect"
	a.jobStarted = time.Now()
	a.mu.Unlock()
	dueData, dueError := a.command("monitor-due")
	var due struct{ Modules []string }
	if dueError != nil || json.Unmarshal(dueData, &due) != nil || len(due.Modules) == 0 {
		a.mu.Lock()
		a.busy = false
		a.jobKind = ""
		a.mu.Unlock()
		return
	}
	out, err := a.command("collect", "--modules", strings.Join(due.Modules, ","), "--depth", "all")
	collectionOutput := append([]byte(nil), out...)
	if a.site == nil {
		a.syncAfterCollection()
	}
	indicators, indicatorError := a.command("refresh-indicators")
	if indicatorError != nil {
		out = append(out, []byte(" Indicators: failed; see market panel.")...)
	} else {
		out = append(out, indicators...)
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	a.busy = false
	a.jobKind = ""
	if err != nil {
		log.Printf("Background job failed: %v; output: %s", err, out)
		a.last = publicJobResult(err, collectionOutput)
	} else {
		a.last = "Completed: " + string(out)
	}
}

func running(url string) bool {
	client := &http.Client{Timeout: 800 * time.Millisecond}
	response, err := client.Get(url + "/api/auth/status")
	if err != nil {
		return false
	}
	response.Body.Close()
	return response.StatusCode == http.StatusOK
}

func runningVersion(url string) (string, bool) {
	client := &http.Client{Timeout: 800 * time.Millisecond}
	response, err := client.Get(url + "/api/app-info")
	if err == nil {
		defer response.Body.Close()
		var info struct {
			Version string `json:"version"`
		}
		if response.StatusCode == http.StatusOK && json.NewDecoder(response.Body).Decode(&info) == nil {
			return info.Version, true
		}
	}
	return "", running(url)
}

func stopRunning(url string) bool {
	request, err := http.NewRequest(http.MethodPost, url+"/api/shutdown", nil)
	if err != nil {
		return false
	}
	request.Header.Set("X-PAT-Request", "local")
	client := &http.Client{Timeout: 1200 * time.Millisecond}
	response, err := client.Do(request)
	if err != nil {
		return false
	}
	response.Body.Close()
	if response.StatusCode != http.StatusAccepted {
		return false
	}
	for attempt := 0; attempt < 20; attempt++ {
		time.Sleep(100 * time.Millisecond)
		if !running(url) {
			return true
		}
	}
	return false
}

func browserURL(address string) string {
	host, port, err := net.SplitHostPort(address)
	if err != nil {
		return "http://127.0.0.1:8080"
	}
	if host == "" || host == "0.0.0.0" || host == "::" {
		host = "127.0.0.1"
	}
	return "http://" + net.JoinHostPort(host, port)
}

func localListenAddress(address string) bool {
	host, _, err := net.SplitHostPort(address)
	if err != nil {
		return false
	}
	host = strings.Trim(host, "[]")
	return strings.EqualFold(host, "localhost") || net.ParseIP(host).IsLoopback()
}

var legacyLaunchers = []string{
	"setup_admin.py",
	"Start-PAT.bat",
	"Start-PAT-Quiet.bat",
	"Open-PAT.vbs",
	"Stop-PAT.vbs",
	"launch_pat.py",
}

func archiveLegacyLaunchers(root string) {
	backup := ""
	for _, name := range legacyLaunchers {
		obsolete := filepath.Join(root, name)
		info, err := os.Stat(obsolete)
		if err != nil || !info.Mode().IsRegular() {
			continue
		}
		if backup == "" {
			backup = filepath.Join(root, ".pat-backups", time.Now().Format("20060102-150405"), "legacy-launchers")
			if err := os.MkdirAll(backup, 0700); err != nil {
				log.Printf("Cannot archive old launch scripts: %v", err)
				return
			}
		}
		if err := os.Rename(obsolete, filepath.Join(backup, name)); err != nil {
			log.Printf("Cannot archive obsolete %s: %v", name, err)
		} else {
			log.Printf("Archived obsolete launcher: %s", name)
		}
	}
}

func startupFailure(root string, err error) {
	log.Printf("Startup failed: %v", err)
	if runtime.GOOS != "windows" {
		return
	}
	path := filepath.Join(root, "data", "startup-error.html")
	body := "<!doctype html><meta charset=utf-8><title>PAT Intelligence</title><style>body{font:18px Segoe UI,sans-serif;max-width:720px;margin:60px auto;padding:24px;color:#14334b}div{padding:20px;border-left:5px solid #b45f06;background:#fff4df}code{background:#edf2f4;padding:2px 5px}</style><h1>เปิด PAT Intelligence ไม่สำเร็จ</h1><div>" + html.EscapeString(publicError(err)) + "</div><p>ตรวจว่าได้ติดตั้ง Windows Python 3.11 ขึ้นไปและเลือก Add Python to PATH จากนั้นดับเบิลคลิก <code>pat-intelligence.exe</code> อีกครั้ง</p><p>รายละเอียดเพิ่มเติมอยู่ที่ <code>background\\data\\pat-intelligence.log</code></p>"
	if os.WriteFile(path, []byte(body), 0600) == nil {
		openBrowser("file:///" + strings.ReplaceAll(filepath.ToSlash(path), " ", "%20"))
	}
}

func applySourceMigrations(root string) error {
	path := filepath.Join(root, "config", "sources.json")
	data, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	var sources []map[string]any
	if err := json.Unmarshal(data, &sources); err != nil {
		return err
	}
	changed := false
	for _, source := range sources {
		if enable, ok := source["migration_enable_once"].(bool); ok && enable {
			source["enabled"] = true
			delete(source, "migration_enable_once")
			changed = true
		}
	}
	if !changed {
		return nil
	}
	updated, err := json.MarshalIndent(sources, "", "  ")
	if err != nil {
		return err
	}
	updated = append(updated, '\n')
	return os.WriteFile(path, updated, 0600)
}

func sourceVersion(value any) float64 {
	switch number := value.(type) {
	case float64:
		return number
	case int:
		return float64(number)
	}
	return 0
}

func mergeLegacySources(legacyPath, currentPath string) error {
	legacyData, err := os.ReadFile(legacyPath)
	if err != nil {
		return err
	}
	currentData, err := os.ReadFile(currentPath)
	if err != nil {
		return err
	}
	var legacy, current []map[string]any
	if err := json.Unmarshal(legacyData, &legacy); err != nil {
		return err
	}
	if err := json.Unmarshal(currentData, &current); err != nil {
		return err
	}
	byName := make(map[string]map[string]any, len(legacy))
	for _, source := range legacy {
		if name, ok := source["name"].(string); ok && name != "" {
			byName[name] = source
		}
	}
	preserved := []string{"enabled", "pages_enabled", "feed_url", "page_hosts", "rights_basis", "page_delay_seconds", "priority"}
	for _, source := range current {
		name, _ := source["name"].(string)
		previous := byName[name]
		if previous == nil {
			continue
		}
		connectorUpgrade := sourceVersion(source["connector_version"]) > sourceVersion(previous["connector_version"])
		if !connectorUpgrade {
			delete(source, "migration_enable_once")
		}
		for _, key := range preserved {
			value, exists := previous[key]
			if !exists {
				continue
			}
			if connectorUpgrade && (key == "enabled" || key == "pages_enabled" || key == "feed_url" || key == "page_hosts" || key == "rights_basis" || key == "page_delay_seconds") {
				continue
			}
			if source["kind"] == "feed_candidate" && previous["kind"] == "reference" && previous["feed_url"] == nil && (key == "enabled" || key == "feed_url" || key == "rights_basis") {
				continue
			}
			source[key] = value
		}
		delete(byName, name)
	}
	for _, source := range legacy {
		name, _ := source["name"].(string)
		if _, exists := byName[name]; exists {
			current = append(current, source)
			delete(byName, name)
		}
	}
	updated, err := json.MarshalIndent(current, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(currentPath, append(updated, '\n'), 0600)
}

func prepareWindowsLayout(installRoot string) (string, error) {
	systemRoot := filepath.Join(installRoot, "background")
	if info, err := os.Stat(filepath.Join(systemRoot, "config", "sources.json")); err != nil || info.IsDir() {
		return installRoot, nil
	}
	if err := os.MkdirAll(filepath.Join(systemRoot, "data"), 0700); err != nil {
		return "", err
	}
	stamp := time.Now().Format("20060102-150405")
	backup := filepath.Join(systemRoot, ".pat-backups", stamp, "legacy-layout")
	legacyData := filepath.Join(installRoot, "data")
	if entries, err := os.ReadDir(legacyData); err == nil {
		for _, entry := range entries {
			source := filepath.Join(legacyData, entry.Name())
			target := filepath.Join(systemRoot, "data", entry.Name())
			if _, err := os.Stat(target); os.IsNotExist(err) {
				if err := os.Rename(source, target); err != nil {
					return "", fmt.Errorf("move existing data: %w", err)
				}
				continue
			}
			conflict := filepath.Join(backup, "data-conflicts", entry.Name())
			if err := os.MkdirAll(filepath.Dir(conflict), 0700); err != nil {
				return "", err
			}
			if err := os.Rename(source, conflict); err != nil {
				return "", fmt.Errorf("preserve existing data conflict: %w", err)
			}
		}
		_ = os.Remove(legacyData)
	}
	legacyConfig := filepath.Join(installRoot, "config", "sources.json")
	currentConfig := filepath.Join(systemRoot, "config", "sources.json")
	if _, err := os.Stat(legacyConfig); err == nil {
		if err := mergeLegacySources(legacyConfig, currentConfig); err != nil {
			return "", fmt.Errorf("preserve source settings: %w", err)
		}
	}
	legacyItems := []string{"collector", "config", "web", "seed", "docs", "README.md", "READ-ME.txt", "update_pat.py", "Update-PAT.bat", "Install-Import-Tools.bat", "requirements-import.txt", "Check-Collector.bat", "check_collector.py"}
	for _, name := range legacyItems {
		source := filepath.Join(installRoot, name)
		if _, err := os.Stat(source); err != nil {
			continue
		}
		target := filepath.Join(backup, name)
		if err := os.MkdirAll(filepath.Dir(target), 0700); err != nil {
			return "", err
		}
		if err := os.Rename(source, target); err != nil {
			log.Printf("Cannot archive old layout item %s: %v", name, err)
		}
	}
	legacyBackups := filepath.Join(installRoot, ".pat-backups")
	if _, err := os.Stat(legacyBackups); err == nil {
		target := filepath.Join(systemRoot, ".pat-backups", stamp, "previous-root-backups")
		if err := os.MkdirAll(filepath.Dir(target), 0700); err == nil {
			if err := os.Rename(legacyBackups, target); err != nil {
				log.Printf("Cannot move previous updater backups: %v", err)
			}
		}
	}
	return systemRoot, nil
}

func main() {
	defaultRoot := "."
	defaultPython := "python3"
	defaultInterval := time.Duration(0)
	if runtime.GOOS == "windows" {
		defaultRoot = ""
		defaultPython = "python"
		defaultInterval = 5 * time.Minute
	}
	root := flag.String("root", defaultRoot, "Project directory")
	python := flag.String("python", defaultPython, "Python executable")
	listen := flag.String("listen", "127.0.0.1:8080", "Listen address; external binding requires protected reverse proxy")
	interval := flag.Duration("collect-interval", defaultInterval, "Scheduled collection interval; 0 disables")
	hosted := flag.Bool("website", false, "Serve the public read-only news and Master Prompt website")
	localTools := flag.String("review-listen", "", "Optional loopback-only dashboard address for website management")
	flag.Parse()
	var site *website
	if *localTools != "" && (!*hosted || !localListenAddress(*localTools)) {
		log.Fatal("-review-listen requires -website and a loopback address")
	}
	if *hosted {
		origin := os.Getenv("PAT_PUBLIC_URL")
		if origin == "" {
			origin = os.Getenv("RENDER_EXTERNAL_URL")
		}
		var err error
		site, err = newWebsite(origin)
		if err != nil {
			log.Fatal(err)
		}
	} else if !localListenAddress(*listen) {
		log.Fatal("local Windows edition only accepts a loopback listen address")
	}
	selectedRoot := *root
	installRoot := ""
	if selectedRoot == "" {
		executable, err := os.Executable()
		if err != nil {
			log.Fatal(err)
		}
		installRoot = filepath.Dir(executable)
		selectedRoot = installRoot
		if _, err := os.Stat(filepath.Join(installRoot, "background", "config", "sources.json")); err == nil {
			selectedRoot = filepath.Join(installRoot, "background")
		}
	}
	absolute, err := filepath.Abs(selectedRoot)
	if err != nil {
		log.Fatal(err)
	}
	listenAddress := *listen
	url := browserURL(listenAddress)
	oldInstance := false
	if site == nil {
		if version, active := runningVersion(url); active {
			if version == appVersion {
				openBrowser(url + "/?version=" + appVersion)
				return
			}
			if !stopRunning(url) {
				if installRoot != "" && selectedRoot != installRoot {
					startupFailure(absolute, fmt.Errorf("an older PAT Intelligence process is still running; close it before the folder upgrade"))
					return
				}
				// A pre-versioned copy may still be running. Use a free local port so
				// this executable opens the current interface immediately.
				if runtime.GOOS == "windows" && listenAddress == "127.0.0.1:8080" {
					listenAddress = "127.0.0.1:0"
					oldInstance = true
				} else {
					startupFailure(absolute, fmt.Errorf("an older PAT Intelligence process is still running; close it and open this version again"))
					return
				}
			}
		}
	}
	if installRoot != "" {
		selectedRoot, err = prepareWindowsLayout(installRoot)
		if err != nil {
			startupFailure(installRoot, fmt.Errorf("background folder migration failed: %w", err))
			return
		}
		absolute, err = filepath.Abs(selectedRoot)
		if err != nil {
			log.Fatal(err)
		}
	}
	os.MkdirAll(filepath.Join(absolute, "data"), 0700)
	if runtime.GOOS == "windows" {
		if err := applySourceMigrations(absolute); err != nil {
			startupFailure(absolute, fmt.Errorf("source configuration migration failed: %w", err))
			return
		}
		if output, err := os.OpenFile(filepath.Join(absolute, "data", "pat-intelligence.log"), os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0600); err == nil {
			log.SetOutput(output)
		}
		archiveLegacyLaunchers(absolute)
	}
	if _, err := exec.LookPath(*python); err != nil {
		if site != nil {
			log.Fatal(err)
		}
		startupFailure(absolute, fmt.Errorf("Windows Python 3.11+ was not found in PATH"))
		return
	}
	if site != nil {
		for _, name := range []string{"index.html", "archive.js", "news.json"} {
			if _, err := os.Stat(filepath.Join(absolute, "dist", "website", name)); err != nil {
				log.Fatal("run python -m scripts.build_website --hosted first: ", err)
			}
		}
	}
	a := &app{site: site, root: absolute, python: *python, last: "No collection job started", shutdown: make(chan struct{}, 1)}
	if site == nil && !oldInstance {
		// Initialize and migrate once before running either writer in parallel.
		if _, err := a.command("status"); err != nil {
			startupFailure(absolute, fmt.Errorf("local database setup failed: %w", err))
			return
		}
		archiveCtx, stopArchive := context.WithCancel(context.Background())
		defer stopArchive()
		archiveArgs := []string{"-X", "utf8", "-m", "collector", "desktop-archive"}
		if *interval == 0 {
			archiveArgs = append(archiveArgs, "--offline")
		}
		archive := exec.CommandContext(archiveCtx, a.python, archiveArgs...)
		archive.Dir = a.root
		hideProcess(archive)
		archive.Stderr = log.Writer()
		if err := archive.Start(); err != nil {
			log.Printf("Cannot start archive merge: %v", err)
		} else {
			defer func() { stopArchive(); _ = archive.Wait() }()
		}
	} else if _, err := os.Stat(filepath.Join(absolute, "data", "news.sqlite3")); site != nil && os.IsNotExist(err) {
		seed := filepath.Join(absolute, "seed", "collected-news.jsonl")
		if _, err := os.Stat(seed); err == nil {
			if _, err := a.command("import", seed); err != nil {
				if site != nil {
					log.Fatal(err)
				}
				startupFailure(absolute, fmt.Errorf("initial data import failed: %w", err))
				return
			}
		}
	}
	if *interval > 0 && !oldInstance {
		go func() {
			a.scheduledCollection()
			poll := *interval
			if poll > 5*time.Minute {
				poll = 5 * time.Minute
			}
			ticker := time.NewTicker(poll)
			defer ticker.Stop()
			for range ticker.C {
				a.scheduledCollection()
			}
		}()
	}
	listener, err := net.Listen("tcp", listenAddress)
	if err != nil {
		if site != nil {
			log.Fatal(err)
		}
		startupFailure(absolute, fmt.Errorf("cannot start local application: %w", err))
		return
	}
	server := &http.Server{Handler: a.handler(), ReadHeaderTimeout: 5 * time.Second}
	errors := make(chan error, 2)
	if *localTools != "" {
		local, err := net.Listen("tcp", *localTools)
		if err != nil {
			log.Fatal(err)
		}
		if !localListenAddress(local.Addr().String()) {
			log.Fatal("dashboard must use loopback")
		}
		tools := &http.Server{Handler: a.localHandler(), ReadHeaderTimeout: 5 * time.Second}
		defer tools.Close()
		log.Printf("Local dashboard listening on %s", local.Addr())
		go func() { errors <- tools.Serve(local) }()
	}
	go func() { errors <- server.Serve(listener) }()
	url = browserURL(listener.Addr().String())
	log.Printf("PAT Intelligence %s listening on %s", appVersion, listener.Addr().String())
	if site == nil {
		openBrowser(url + "/?version=" + appVersion)
	}
	select {
	case <-a.shutdown:
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		if err := server.Shutdown(ctx); err != nil {
			log.Printf("Shutdown error: %v", err)
		}
	case err := <-errors:
		if err != nil && err != http.ErrServerClosed {
			startupFailure(absolute, err)
		}
	}
}
