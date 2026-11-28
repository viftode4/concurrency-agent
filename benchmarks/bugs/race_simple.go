// race_simple.go — Simple data race on a shared counter in Go.
// Bug: Two goroutines increment a shared variable without synchronization.
// Known bug type: data_race
package main

import (
	"fmt"
	"sync"
)

func main() {
	counter := 0
	var wg sync.WaitGroup

	wg.Add(2)
	go func() {
		defer wg.Done()
		for i := 0; i < 100000; i++ {
			counter++ // DATA RACE: unsynchronized increment
		}
	}()

	go func() {
		defer wg.Done()
		for i := 0; i < 100000; i++ {
			counter++ // DATA RACE: unsynchronized increment
		}
	}()

	wg.Wait()
	fmt.Printf("Counter: %d (expected 200000)\n", counter)
}
