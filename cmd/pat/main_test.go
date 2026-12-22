package main

import (
	"encoding/json"
	"fmt"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
	"unicode/utf8"
)

func TestLocalApplicationRejectsExternalHostnamesAndCrossSiteMutation(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "config"), 0700)
	os.WriteFile(filepath.Join(root, "config", "sources.json"), []byte(`[]`), 0600)
	a := &app{root: root, runner: func(args ...string) ([]byte, error) { return []byte(`{"items":[],"total":0}`), nil }}
	for _, tc := range []struct {
		host string
		want int
	}{{"localhost", 200}, {"127.0.0.1:8080", 200}, {"pat.example.org", 403}, {"attacker.invalid", 403}} {
		req := httptest.NewRequest("GET", "http://"+tc.host+"/api/articles", nil)
		response := httptest.NewRecorder()
		a.handler().ServeHTTP(response, req)
		if response.Code != tc.want {
			t.Fatalf("%s returned %d", tc.host, response.Code)
		}
	}
	req := httptest.NewRequest("POST", "http://localhost/api/job", nil)
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, req)
	if response.Code != 403 {
		t.Fatal("cross-site form request must fail")
	}
}

func TestSourceMigrationEnablesNewManagedConnectorOnce(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "config"), 0700)
	path := filepath.Join(root, "config", "sources.json")
	os.WriteFile(path, []byte(`[{"name":"Royal Thai Government","enabled":false,"migration_enable_once":true},{"name":"Custom","enabled":false}]`), 0600)
	if err := applySourceMigrations(root); err != nil {
		t.Fatal(err)
	}
	var sources []map[string]any
	data, _ := os.ReadFile(path)
	if json.Unmarshal(data, &sources) != nil || sources[0]["enabled"] != true {
		t.Fatal("managed connector was not enabled")
	}
	if _, exists := sources[0]["migration_enable_once"]; exists {
		t.Fatal("one-time migration marker was retained")
	}
	if sources[1]["enabled"] != false {
		t.Fatal("unrelated source setting changed")
	}
	sources[0]["enabled"] = false
	data, _ = json.Marshal(sources)
	os.WriteFile(path, data, 0600)
	if err := applySourceMigrations(root); err != nil {
		t.Fatal(err)
	}
	data, _ = os.ReadFile(path)
	json.Unmarshal(data, &sources)
	if sources[0]["enabled"] != false {
		t.Fatal("user choice was overwritten after the one-time migration")
	}
}

func TestBackgroundLayoutPreservesLegacyDataAndSourceSettings(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "background", "config"), 0700)
	os.MkdirAll(filepath.Join(root, "background", "web"), 0700)
	os.WriteFile(filepath.Join(root, "background", "config", "sources.json"), []byte(`[{"name":"Thai PBS","enabled":true},{"name":"BBC","enabled":true}]`), 0600)
	os.MkdirAll(filepath.Join(root, "data"), 0700)
	os.WriteFile(filepath.Join(root, "data", "news.sqlite3"), []byte("legacy-news"), 0600)
	os.MkdirAll(filepath.Join(root, "config"), 0700)
	os.WriteFile(filepath.Join(root, "config", "sources.json"), []byte(`[{"name":"Thai PBS","enabled":false},{"name":"Custom","enabled":true}]`), 0600)
	os.MkdirAll(filepath.Join(root, "web"), 0700)
	os.WriteFile(filepath.Join(root, "web", "old.html"), []byte("old"), 0600)
	selected, err := prepareWindowsLayout(root)
	if err != nil || selected != filepath.Join(root, "background") {
		t.Fatalf("background layout not selected: root=%s error=%v", selected, err)
	}
	if data, err := os.ReadFile(filepath.Join(selected, "data", "news.sqlite3")); err != nil || string(data) != "legacy-news" {
		t.Fatal("legacy database was not preserved")
	}
	var sources []map[string]any
	data, _ := os.ReadFile(filepath.Join(selected, "config", "sources.json"))
	if json.Unmarshal(data, &sources) != nil || sources[0]["enabled"] != false || sources[2]["name"] != "Custom" {
		t.Fatalf("legacy source settings were not merged: %s", data)
	}
	if _, err := os.Stat(filepath.Join(root, "web")); !os.IsNotExist(err) {
		t.Fatal("legacy web folder remains in the main folder")
	}
	matches, _ := filepath.Glob(filepath.Join(selected, ".pat-backups", "*", "legacy-layout", "web", "old.html"))
	if len(matches) != 1 {
		t.Fatal("legacy support files were not archived")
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

func TestArticlesUseCatalogFilter(t *testing.T) {
	var got []string
	a := &app{runner: func(args ...string) ([]byte, error) {
		got = append([]string(nil), args...)
		return []byte(`{"items":[],"total":0}`), nil
	}}
	request := httptest.NewRequest("GET", "http://localhost:8080/api/articles?catalog=energy_costs&q=brent&page=2", nil)
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	if response.Code != 200 || strings.Join(got, " ") != "list --query brent --page 2 --catalog energy_costs" {
		t.Fatalf("catalog was not passed to Python: status=%d args=%v", response.Code, got)
	}
	request = httptest.NewRequest("GET", "http://localhost:8080/api/articles?catalog=entertainment", nil)
	response = httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	if response.Code != 400 {
		t.Fatalf("invalid catalog returned %d", response.Code)
	}
}

func TestStateReportsCollectionProgressMetadata(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "config"), 0700)
	os.WriteFile(filepath.Join(root, "config", "sources.json"), []byte(`[]`), 0600)
	started := time.Date(2026, 10, 14, 3, 0, 0, 0, time.UTC)
	a := &app{root: root, busy: true, jobKind: "collect", jobStarted: started, runner: func(args ...string) ([]byte, error) {
		return []byte(`{"runs":[],"observed_records_by_publisher_year":[]}`), nil
	}}
	request := httptest.NewRequest("GET", "http://localhost:8080/api/state", nil)
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	var state struct {
		Busy         bool   `json:"busy"`
		JobKind      string `json:"job_kind"`
		JobStartedAt string `json:"job_started_at"`
	}
	if response.Code != 200 || json.Unmarshal(response.Body.Bytes(), &state) != nil || !state.Busy || state.JobKind != "collect" || state.JobStartedAt != started.Format(time.RFC3339Nano) {
		t.Fatalf("progress metadata missing: status=%d body=%s", response.Code, response.Body.String())
	}
}

func TestStateHidesPythonTracebackAndWindowsPaths(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "config"), 0700)
	os.WriteFile(filepath.Join(root, "config", "sources.json"), []byte(`[]`), 0600)
	a := &app{root: root, runner: func(args ...string) ([]byte, error) {
		return nil, fmt.Errorf(`exit status 1: Traceback File "C:\\PAT\\collector\\__main__.py": sqlite3.OperationalError: database is locked`)
	}}
	request := httptest.NewRequest("GET", "http://localhost:8080/api/state", nil)
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	body := response.Body.String()
	if response.Code != 500 || strings.Contains(body, "Traceback") || strings.Contains(body, "collector") || strings.Contains(body, `C:\\PAT`) {
		t.Fatalf("internal traceback was exposed: %s", body)
	}
	if !strings.Contains(body, "ฐานข้อมูลกำลังอัปเดต") {
		t.Fatalf("friendly database message missing: %s", body)
	}
}

func TestBackgroundJobResultHidesTechnicalOutput(t *testing.T) {
	message := publicJobResult(fmt.Errorf(`exit status 1: Traceback File "C:\\PAT\\collector.py": database is locked`), []byte("Traceback from stdout"))
	if strings.Contains(message, "Traceback") || strings.Contains(message, `C:\\PAT`) || !strings.Contains(message, "ฐานข้อมูลกำลังอัปเดต") {
		t.Fatalf("technical job output was exposed: %s", message)
	}
	summary := publicJobResult(fmt.Errorf("one source failed"), []byte(`{"inserted":3,"failed_sources":1}`))
	if !strings.Contains(summary, `"inserted":3`) {
		t.Fatalf("safe partial result was hidden: %s", summary)
	}
}

func TestLocalModeOpensWithoutAccountSetupOrLogin(t *testing.T) {
	a := &app{}
	request := httptest.NewRequest("GET", "http://127.0.0.1:8080/api/auth/status", nil)
	request.RemoteAddr = "127.0.0.1:54321"
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	if response.Code != 200 {
		t.Fatalf("local status returned %d", response.Code)
	}
	var status struct {
		Authenticated bool     `json:"authenticated"`
		LocalMode     bool     `json:"local_mode"`
		SetupNeeded   bool     `json:"setup_needed"`
		User          identity `json:"user"`
	}
	if json.Unmarshal(response.Body.Bytes(), &status) != nil || !status.Authenticated || !status.LocalMode || status.SetupNeeded {
		t.Fatal("local mode required account setup or login")
	}
	if status.User.Username != "ผู้ตรวจทานในเครื่อง" || status.User.Role != "reviewer" {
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
	root := t.TempDir()
	if err := os.Mkdir(filepath.Join(root, "data"), 0700); err != nil {
		t.Fatal(err)
	}
	a := &app{root: root, busy: true, runner: func(args ...string) ([]byte, error) {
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
	if calls != 4 || a.busy {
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

func TestLocalReviewerCanUseReviewTools(t *testing.T) {
	root := t.TempDir()
	os.MkdirAll(filepath.Join(root, "data"), 0700)
	var last map[string]any
	a := &app{root: root, runner: func(args ...string) ([]byte, error) {
		if args[0] == "assistant" {
			data, _ := os.ReadFile(args[2])
			json.Unmarshal(data, &last)
		}
		return []byte(`{"items":[]}`), nil
	}}
	r := httptest.NewRequest("POST", "http://localhost:8080/api/assistant", strings.NewReader(`{"action":"history","_user_id":99,"_admin":false}`))
	r.Header.Set("X-PAT-Request", "local")
	w := httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	if w.Code != 200 || last["_user_id"] != float64(0) || last["_admin"] != true || last["_reviewer"] != "ผู้ตรวจทานในเครื่อง" {
		t.Fatal("local reviewer did not receive review tools")
	}
}

func TestLocalReviewerCanStopApplication(t *testing.T) {
	a := &app{shutdown: make(chan struct{}, 1)}
	request := httptest.NewRequest("POST", "http://127.0.0.1:8080/api/shutdown", nil)
	request.RemoteAddr = "127.0.0.1:54321"
	request.Header.Set("X-PAT-Request", "local")
	response := httptest.NewRecorder()
	a.handler().ServeHTTP(response, request)
	if response.Code != 202 {
		t.Fatalf("local reviewer shutdown returned %d", response.Code)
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

func TestLocalEditionOnlyBindsLoopback(t *testing.T) {
	for _, address := range []string{"127.0.0.1:8080", "localhost:8080", "[::1]:8080"} {
		if !localListenAddress(address) {
			t.Fatalf("local address rejected: %s", address)
		}
	}
	for _, address := range []string{"0.0.0.0:8080", ":8080", "pat.example.org:8080"} {
		if localListenAddress(address) {
			t.Fatalf("external address accepted: %s", address)
		}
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

func TestAnnualPromptOnlyOnDesktop(t *testing.T) {
	root := t.TempDir()
	if err := os.MkdirAll(filepath.Join(root, "data"), 0700); err != nil {
		t.Fatal(err)
	}
	a := &app{root: root, runner: func(args ...string) ([]byte, error) {
		if args[0] != "assistant" {
			t.Fatalf("unexpected command %q", args[0])
		}
		return []byte(`{"batches":[]}`), nil
	}}
	for _, tc := range []struct {
		site   *website
		addr   string
		status int
	}{
		{nil, "127.0.0.1:4200", 200}, {nil, "192.0.2.4:4200", 404}, {&website{}, "127.0.0.1:4200", 404},
	} {
		a.site = tc.site
		r := httptest.NewRequest("POST", "http://localhost/api/assistant", strings.NewReader(`{"action":"annual_prompt","year":2025,"scope":"pat"}`))
		r.Header.Set("X-PAT-Request", "local")
		r.RemoteAddr = tc.addr
		w := httptest.NewRecorder()
		a.localHandler().ServeHTTP(w, r)
		if w.Code != tc.status {
			t.Errorf("site=%v, address=%s: got %d, want %d", tc.site, tc.addr, w.Code, tc.status)
		}
	}
}
