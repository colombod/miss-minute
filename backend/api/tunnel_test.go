package handler

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"testing"
)

func TestVerify(t *testing.T) {
	body := []byte(`{"id":"d3827409-e063-49e3-93ca-69a9af49b996","message":"hello","at":100}`)
	mac := hmac.New(sha256.New, []byte("fixture"))
	mac.Write([]byte("miss-minute/wrath/v1\n"))
	mac.Write(body)
	signature := hex.EncodeToString(mac.Sum(nil))
	if !verify(body, signature, "fixture", 101) || verify(body, signature, "different", 101) || verify(body, signature, "fixture", 170) || verify(body, "", "fixture", 101) || verify(body, signature, "fixture", 80) {
		t.Fatal("bad dispatch authorization")
	}
}
