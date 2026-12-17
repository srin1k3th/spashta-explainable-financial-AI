// Command mockbank serves the separately hosted, simulated loan decision endpoint.
package main

import (
	"flag"
	"log"
	"net/http"
	"time"

	"github.com/srin1k3th/k_hacks_finals/loans/bank"
)

func main() {
	addr := flag.String("addr", "127.0.0.1:8766", "simulated bank listen address")
	flag.Parse()
	handler, err := bank.Handler()
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{
		Addr: *addr, Handler: handler, ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout: 8 * time.Second, WriteTimeout: 8 * time.Second,
	}
	log.Printf("Simulated bank listening on %s", *addr)
	log.Fatal(server.ListenAndServe())
}
