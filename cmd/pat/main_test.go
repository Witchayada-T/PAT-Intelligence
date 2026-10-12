package main

import (
	"encoding/json"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"testing"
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
func TestScheduledJobDoesNotDuplicateActiveJob(t *testing.T) {
	calls := 0
	a := &app{busy: true, runner: func(args ...string) ([]byte, error) { calls++; return []byte(`{}`), nil }}
	a.scheduledCollection()
	if calls != 0 {
		t.Fatal("scheduled job ran during active job")
	}
	a.busy = false
	a.scheduledCollection()
	if calls != 2 || a.busy {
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
