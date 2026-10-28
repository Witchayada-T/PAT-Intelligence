//go:build darwin

package main

import "os/exec"

func hideProcess(command *exec.Cmd) {}

func openBrowser(url string) {
	_ = exec.Command("open", url).Start()
}
