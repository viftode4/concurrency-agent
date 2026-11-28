// race_flag.go — Flag-based synchronization without proper ordering in Go.
// Bug: Goroutine reads shared data relying on a flag without sync primitives.
// Known bug type: data_race
package main

import (
	"fmt"
	"sync"
)

var (
	data int
	flag bool
)

func writer(wg *sync.WaitGroup) {
	defer wg.Done()
	data = 42   // Write shared data
	flag = true // Signal completion (DATA RACE: no sync)
}

func reader(wg *sync.WaitGroup) {
	defer wg.Done()
	for !flag { // DATA RACE: flag read without sync
		// busy-wait
	}
	if data != 42 { // DATA RACE: may read stale data
		fmt.Printf("BUG: data = %d, expected 42\n", data)
	} else {
		fmt.Printf("OK: data = %d\n", data)
	}
}

func main() {
	var wg sync.WaitGroup
	wg.Add(2)
	go reader(&wg)
	go writer(&wg)
	wg.Wait()
}
