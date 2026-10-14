package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
	"unicode/utf8"
)

func TestHostedAccessAndMutationProtection(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "config"), 0700)
	os.WriteFile(filepath.Join(root, "config", "sources.json"), []byte(`[]`), 0600)
	a := &app{root: root, hosts: []string{"pat.example.org"}, runner: func(args ...string) ([]byte, error) { return []byte(`{"items":[],"total":0}`), nil }}
	for _, tc := range []struct {
		host string
		want int
	}{{"pat.example.org", 200}, {"pat.example.org:443", 200}, {"attacker.invalid", 403}} {
		req := httptest.NewRequest("GET", "http://"+tc.host+"/api/articles", nil)
		response := httptest.NewRecorder()
		a.handler().ServeHTTP(response, req)
		if response.Code != tc.want {
			t.Fatalf("%s returned %d", tc.host, response.Code)
		}
	}
	req := httptest.NewRequest("POST", "http://pat.example.org/api/job", nil)
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, req)
	if response.Code != 403 {
		t.Fatal("cross-site form request must fail")
	}
}

func TestLocalhostAllowedOnAnyLocalPort(t *testing.T) {
	a := &app{}
	for _, host := range []string{"localhost:8080", "localhost:18081", "127.0.0.1:18081", "[::1]:18081"} {
		if !a.allowedHost(host) {
			t.Fatalf("local host %s was rejected", host)
		}
	}
	if a.allowedHost("attacker.invalid:18081") {
		t.Fatal("unconfigured external host was accepted")
	}
}

func TestLocalModeOpensWithoutAdministratorSetupOrLogin(t *testing.T) {
	a := &app{authEnabled: false}
	request := httptest.NewRequest("GET", "http://127.0.0.1:8080/api/auth/status", nil)
	request.RemoteAddr = "127.0.0.1:54321"
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	if response.Code != 200 {
		t.Fatalf("local status returned %d", response.Code)
	}
	var status struct {
		Authenticated bool     `json:"authenticated"`
		Demo          bool     `json:"demo"`
		SetupNeeded   bool     `json:"setup_needed"`
		User          identity `json:"user"`
	}
	if json.Unmarshal(response.Body.Bytes(), &status) != nil || !status.Authenticated || !status.Demo || status.SetupNeeded {
		t.Fatal("local mode required account setup or login")
	}
	if status.User.Username != "ผู้ตรวจทานในเครื่อง" || status.User.Role != "admin" {
		t.Fatal("local reviewer identity missing")
	}
	for _, path := range []string{"/api/auth/setup", "/api/auth/login", "/api/accounts"} {
		request = httptest.NewRequest("POST", "http://127.0.0.1:8080"+path, strings.NewReader(`{}`))
		request.RemoteAddr = "127.0.0.1:54321"
		response = httptest.NewRecorder()
		a.handler().ServeHTTP(response, request)
		if response.Code != 404 {
			t.Fatalf("removed local account endpoint %s returned %d", path, response.Code)
		}
	}
}

func TestUserGuideOpensInlineAndPdfDownloads(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "docs"), 0700)
	os.WriteFile(filepath.Join(root, "docs", "PAT-User-Guide.html"), []byte("<h1>guide</h1>"), 0600)
	os.WriteFile(filepath.Join(root, "docs", "PAT-User-Guide.pdf"), []byte("%PDF-fixture"), 0600)
	a := &app{root: root}

	htmlRequest := httptest.NewRequest("GET", "http://localhost:8080/api/user-guide", nil)
	htmlResponse := httptest.NewRecorder()
	a.handler().ServeHTTP(htmlResponse, htmlRequest)
	if htmlResponse.Code != 200 || !strings.HasPrefix(htmlResponse.Header().Get("Content-Disposition"), "inline;") {
		t.Fatal("HTML guide must open in the browser")
	}
	if !strings.Contains(htmlResponse.Header().Get("Content-Security-Policy"), "style-src 'unsafe-inline'") {
		t.Fatal("standalone guide style policy missing")
	}

	pdfRequest := httptest.NewRequest("GET", "http://localhost:8080/api/user-guide?format=pdf", nil)
	pdfResponse := httptest.NewRecorder()
	a.handler().ServeHTTP(pdfResponse, pdfRequest)
	if pdfResponse.Code != 200 || !strings.HasPrefix(pdfResponse.Header().Get("Content-Disposition"), "attachment;") {
		t.Fatal("PDF guide must download")
	}
}
func TestScheduledJobDoesNotDuplicateActiveJob(t *testing.T) {
	calls := 0
	a := &app{busy: true, runner: func(args ...string) ([]byte, error) {
		calls++
		if args[0] == "monitor-due" {
			return []byte(`{"modules":["jetty_port"]}`), nil
		}
		return []byte(`{}`), nil
	}}
	a.scheduledCollection()
	if calls != 0 {
		t.Fatal("scheduled job ran during active job")
	}
	a.busy = false
	a.scheduledCollection()
	if calls != 3 || a.busy {
		t.Fatal("job state did not settle")
	}
}

func TestPythonThaiOutputIgnoresLegacyWindowsEncoding(t *testing.T) {
	python, err := exec.LookPath("python3")
	if err != nil {
		python, err = exec.LookPath("python")
	}
	if err != nil {
		t.Skip("Python unavailable")
	}
	root := t.TempDir()
	module := filepath.Join(root, "collector")
	os.Mkdir(module, 0700)
	os.WriteFile(filepath.Join(module, "__init__.py"), nil, 0600)
	os.WriteFile(filepath.Join(module, "__main__.py"), []byte("import json\nprint(json.dumps({'title':'ข่าวท่าเรือแหลมฉบัง'},ensure_ascii=False))\n"), 0600)
	t.Setenv("PYTHONIOENCODING", "cp874")
	a := &app{root: root, python: python}
	out, err := a.command("list")
	if err != nil {
		t.Fatal(err)
	}
	if !utf8.Valid(out) {
		t.Fatal("Python output is not UTF-8")
	}
	var got struct {
		Title string `json:"title"`
	}
	if err := json.Unmarshal(out, &got); err != nil {
		t.Fatal(err)
	}
	if got.Title != "ข่าวท่าเรือแหลมฉบัง" {
		t.Fatalf("Thai text corrupted: %q", got.Title)
	}
}

func TestAuthenticatedRolesAndAssistantOwnership(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "data"), 0700)
	var last map[string]any
	a := &app{root: root, authEnabled: true, runner: func(args ...string) ([]byte, error) {
		if args[0] == "assistant" {
			data, _ := os.ReadFile(args[2])
			json.Unmarshal(data, &last)
		}
		return []byte(`{"items":[]}`), nil
	}}
	sign := httptest.NewRecorder()
	req := httptest.NewRequest("GET", "http://localhost:8080/", nil)
	a.startSession(sign, req, identity{2, "reader", "user"})
	cookie := sign.Result().Cookies()[0]
	for _, tc := range []struct {
		method, path string
		want         int
	}{{"GET", "/api/articles", 200}, {"GET", "/api/assessments", 403}, {"POST", "/api/support", 403}, {"GET", "/api/accounts", 403}, {"GET", "/api/usage", 200}} {
		r := httptest.NewRequest(tc.method, "http://localhost:8080"+tc.path, nil)
		r.AddCookie(cookie)
		w := httptest.NewRecorder()
		a.handler().ServeHTTP(w, r)
		if w.Code != tc.want {
			t.Fatalf("%s %s: %d", tc.method, tc.path, w.Code)
		}
	}
	r := httptest.NewRequest("POST", "http://localhost:8080/api/assistant", strings.NewReader(`{"action":"history","_user_id":99,"_admin":true}`))
	r.AddCookie(cookie)
	r.Header.Set("X-PAT-Request", "local")
	w := httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 200 || last["_user_id"] != float64(2) || last["_admin"] != false {
		t.Fatal("browser identity must not override authenticated ownership")
	}
	r = httptest.NewRequest("POST", "http://localhost:8080/api/assistant", strings.NewReader(`{"action":"configure"}`))
	r.AddCookie(cookie)
	r.Header.Set("X-PAT-Request", "local")
	w = httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 403 {
		t.Fatal("user changed master prompt")
	}
	a.invalidateSessions(2)
	r = httptest.NewRequest("GET", "http://localhost:8080/api/articles", nil)
	r.AddCookie(cookie)
	w = httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 401 {
		t.Fatal("revoked session accepted")
	}
}
func TestAnonymousApiDeniedAndSharedCookieSecure(t *testing.T) {
	a := &app{authEnabled: true, hosts: []string{"pat.example.org"}}
	r := httptest.NewRequest("GET", "https://pat.example.org/api/articles", nil)
	w := httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 401 {
		t.Fatal("anonymous API request accepted")
	}
	w = httptest.NewRecorder()
	a.startSession(w, r, identity{1, "admin", "admin"})
	c := w.Result().Cookies()[0]
	if !c.HttpOnly || !c.Secure || c.SameSite != http.SameSiteStrictMode {
		t.Fatal("shared cookie protections missing")
	}
}

func TestHostedSetupTokenGateAndUserCannotMutateEconomy(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "data"), 0700)
	calls := 0
	a := &app{root: root, authEnabled: true, hosts: []string{"pat.example.org"}, runner: func(args ...string) ([]byte, error) {
		calls++
		return []byte(`{"id":1,"username":"owner","role":"admin"}`), nil
	}}
	t.Setenv("PAT_ADMIN_SETUP_TOKEN", "fixture-setup-token-32-characters-minimum")
	request := func(body string) int {
		r := httptest.NewRequest("POST", "https://pat.example.org/api/auth/setup", strings.NewReader(body))
		r.Header.Set("X-PAT-Request", "local")
		w := httptest.NewRecorder()
		a.handler().ServeHTTP(w, r)
		return w.Code
	}
	if request(`{"username":"owner","password":"Fixture owner password","setup_token":"wrong"}`) != 403 || calls != 0 {
		t.Fatal("wrong setup token reached account creation")
	}
	if request(`{"username":"owner","password":"Fixture owner password","setup_token":"fixture-setup-token-32-characters-minimum"}`) != 200 || calls != 1 {
		t.Fatal("valid setup rejected")
	}
	sign := httptest.NewRecorder()
	r := httptest.NewRequest("GET", "http://localhost:8080/", nil)
	a.startSession(sign, r, identity{2, "reader", "user"})
	cookie := sign.Result().Cookies()[0]
	r = httptest.NewRequest("POST", "http://localhost:8080/api/economy", strings.NewReader(`{"action":"generate"}`))
	r.Header.Set("X-PAT-Request", "local")
	r.AddCookie(cookie)
	w := httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 403 {
		t.Fatal("user generated administrator report")
	}
	r = httptest.NewRequest("POST", "http://localhost:8080/api/assistant", strings.NewReader(`null`))
	r.Header.Set("X-PAT-Request", "local")
	w = httptest.NewRecorder()
	a.startSession(w, r, identity{1, "owner", "admin"})
	r.AddCookie(w.Result().Cookies()[0])
	w = httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 400 {
		t.Fatal("null JSON must return validation error")
	}
}

func TestLocalFirstAdministratorNeedsNoSetupScript(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "data"), 0700)
	a := &app{root: root, authEnabled: true, runner: func(args ...string) ([]byte, error) {
		return []byte(`{"id":1,"username":"owner","role":"admin"}`), nil
	}}
	r := httptest.NewRequest("POST", "http://127.0.0.1:8080/api/auth/setup", strings.NewReader(`{"username":"owner","password":"Fixture owner password"}`))
	r.RemoteAddr = "127.0.0.1:54321"
	r.Header.Set("X-PAT-Request", "local")
	w := httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 200 || len(w.Result().Cookies()) == 0 {
		t.Fatal("local browser first-administrator setup failed")
	}
}

func TestOnlyLocalAdministratorCanStopApplication(t *testing.T) {
	a := &app{authEnabled: true, shutdown: make(chan struct{}, 1)}
	sign := httptest.NewRecorder()
	base := httptest.NewRequest("GET", "http://127.0.0.1:8080/", nil)
	a.startSession(sign, base, identity{1, "owner", "admin"})
	request := httptest.NewRequest("POST", "http://127.0.0.1:8080/api/shutdown", nil)
	request.RemoteAddr = "127.0.0.1:54321"
	request.Header.Set("X-PAT-Request", "local")
	request.AddCookie(sign.Result().Cookies()[0])
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	if response.Code != 202 {
		t.Fatalf("local administrator shutdown returned %d", response.Code)
	}
	select {
	case <-a.shutdown:
	case <-time.After(time.Second):
		t.Fatal("shutdown signal not delivered")
	}
}

func TestBrowserURLUsesSelectedLocalPort(t *testing.T) {
	if got := browserURL("127.0.0.1:18083"); got != "http://127.0.0.1:18083" {
		t.Fatalf("unexpected browser URL: %s", got)
	}
	if got := browserURL("0.0.0.0:8080"); got != "http://127.0.0.1:8080" {
		t.Fatalf("unexpected wildcard browser URL: %s", got)
	}
}

func TestLegacyLaunchersAreArchivedOutsideActiveFolder(t *testing.T) {
	root := t.TempDir()
	for _, name := range []string{"Open-PAT.vbs", "setup_admin.py"} {
		if err := os.WriteFile(filepath.Join(root, name), []byte("legacy"), 0600); err != nil {
			t.Fatal(err)
		}
	}
	archiveLegacyLaunchers(root)
	for _, name := range []string{"Open-PAT.vbs", "setup_admin.py"} {
		if _, err := os.Stat(filepath.Join(root, name)); !os.IsNotExist(err) {
			t.Fatalf("obsolete launcher still active: %s", name)
		}
		matches, err := filepath.Glob(filepath.Join(root, ".pat-backups", "*", "legacy-launchers", name))
		if err != nil || len(matches) != 1 {
			t.Fatalf("obsolete launcher not archived: %s", name)
		}
	}
}

func TestPartialCollectionFailureKeepsSuccessfulSummary(t *testing.T) {
	a := &app{runner: func(args ...string) ([]byte, error) {
		switch args[0] {
		case "monitor-due":
			return []byte(`{"modules":["jetty_port"]}`), nil
		case "collect":
			return []byte(`{"inserted":3,"failed_sources":1}`), fmt.Errorf("one source failed")
		default:
			return []byte(`[]`), nil
		}
	}}
	a.scheduledCollection()
	if a.busy || !strings.Contains(a.last, `"inserted":3`) {
		t.Fatal("partial success hidden or job stuck")
	}
}
