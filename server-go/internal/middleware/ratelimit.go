package middleware

import (
	"net/http"
	"sync"
	"time"

	"github.com/gin-gonic/gin"
	"golang.org/x/time/rate"
)

// RateLimit is a token-bucket based IP rate limiter middleware.
// r: tokens per second (allowed request rate)
// b: bucket capacity (allowed burst size)
func RateLimit(r float64, b int) gin.HandlerFunc {
	// Store per-IP limiters
	var visitors sync.Map

	// Periodically clean up inactive IPs to prevent memory leaks
	go func() {
		for {
			time.Sleep(time.Minute)
			visitors.Range(func(key, value interface{}) bool {
				limiter := value.(*rate.Limiter)
				// If bucket is full and hasn't been used for a while, IP is inactive
				if limiter.Tokens() == float64(b) {
					visitors.Delete(key)
				}
				return true
			})
		}
	}()

	return func(c *gin.Context) {
		ip := c.ClientIP()

		// Get or create limiter for this IP
		var limiter *rate.Limiter
		if v, ok := visitors.Load(ip); ok {
			limiter = v.(*rate.Limiter)
		} else {
			limiter = rate.NewLimiter(rate.Limit(r), b)
			visitors.Store(ip, limiter)
		}

		if !limiter.Allow() {
			// Calculate wait time for next token
			reserve := limiter.Reserve()
			wait := reserve.Delay()
			reserve.Cancel()

			c.Header("Retry-After", wait.Round(time.Second).String())
			c.JSON(http.StatusTooManyRequests, gin.H{
				"error":       "rate limit exceeded",
				"retry_after": wait.Round(time.Second).String(),
			})
			c.Abort()
			return
		}

		c.Next()
	}
}
