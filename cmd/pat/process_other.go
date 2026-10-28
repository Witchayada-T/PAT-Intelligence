//go:build !windows && !darwin

package main

import "os/exec"

func hideProcess(command *exec.Cmd) {}
func openBrowser(url string)        {}
