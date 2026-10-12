package main

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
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
	if calls != 1 || a.busy {
		t.Fatal("job state did not settle")
	}
}
