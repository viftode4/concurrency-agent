// race_map.go — Concurrent map access without synchronization in Go.
// Bug: Multiple goroutines read/write a shared map without a mutex.
// Known bug type: data_race
package main

import (
	"fmt"
	"sync"
)

func main() {
	m := make(map[string]int)
	var wg sync.WaitGroup

	// Writer goroutine
	wg.Add(1)
	go func() {
		defer wg.Done()
		for i := 0; i < 1000; i++ {
			m[fmt.Sprintf("key%d", i)] = i // DATA RACE: concurrent map write
		}
	}()

	// Reader goroutine
	wg.Add(1)
	go func() {
		defer wg.Done()
		for i := 0; i < 1000; i++ {
			_ = m[fmt.Sprintf("key%d", i)] // DATA RACE: concurrent map read
		}
	}()

	wg.Wait()
	fmt.Printf("Map size: %d\n", len(m))
}
