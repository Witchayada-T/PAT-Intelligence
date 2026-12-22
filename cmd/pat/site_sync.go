package main

import (
	"encoding/json"
	"log"
	"net/http"
)

func (a *app) runSync(req map[string]string) ([]byte, error) {
	a.syncMu.Lock()
	defer a.syncMu.Unlock()
	return a.jsonCommand("site-sync", req)
}

func (a *app) syncAfterCollection() {
	if _, err := a.runSync(map[string]string{"action": "sync"}); err != nil {
		log.Println("Public site synchronization unavailable")
	}
}

func (a *app) siteSync(w http.ResponseWriter, r *http.Request) {
	if !localRequest(r) {
		http.NotFound(w, r)
		return
	}
	req := map[string]string{"action": "status"}
	if r.Method != http.MethodGet {
		if r.Method != http.MethodPost || r.Header.Get("X-PAT-Request") != "local" ||
			json.NewDecoder(http.MaxBytesReader(w, r.Body, 1024)).Decode(&req) != nil ||
			(req["action"] != "pair" && req["action"] != "sync" && req["action"] != "unlink") {
			respond(w, 400, map[string]string{"error": "Invalid sync request"})
			return
		}
	}
	out, err := a.runSync(req)
	if err != nil {
		respond(w, 400, map[string]string{"error": "ตรวจสอบไฟล์เชื่อมต่อและการเชื่อมต่ออินเทอร์เน็ต"})
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Write(out)
}
