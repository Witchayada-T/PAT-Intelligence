//go:build windows

package main

import (
	"os/exec"
	"syscall"
	"unsafe"
)

func hideProcess(command *exec.Cmd) {
	command.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
}

func openBrowser(url string) {
	verb, verbError := syscall.UTF16PtrFromString("open")
	target, targetError := syscall.UTF16PtrFromString(url)
	if verbError == nil && targetError == nil {
		result, _, _ := syscall.NewLazyDLL("shell32.dll").NewProc("ShellExecuteW").Call(
			0,
			uintptr(unsafe.Pointer(verb)),
			uintptr(unsafe.Pointer(target)),
			0,
			0,
			1,
		)
		if result > 32 {
			return
		}
	}
	// Fallback for locked-down Windows configurations where ShellExecute is
	// unavailable. This still uses the user's configured default browser.
	command := exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	command.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	_ = command.Start()
}
