package router

import (
	"net/http"
	"os"
	"strings"
	"time"
	"xiangyinben-go/internal/config"
	"xiangyinben-go/internal/handler"
	"xiangyinben-go/internal/middleware"

	"github.com/gin-contrib/cors"
	"github.com/gin-gonic/gin"
)

func NewRouter(
	cfg *config.Config,
	authH *handler.AuthHandler,
	recordH *handler.RecordHandler,
	asrH *handler.ASRHandler,
	cosH *handler.COSHandler,
	internalH *handler.InternalHandler,
) *gin.Engine {
	r := gin.Default()

	// CORS config - allow H5 page access
	allowedOrigins := strings.Split(cfg.CORSOrigins, ",")
	r.Use(cors.New(cors.Config{
		AllowOrigins:     allowedOrigins,
		AllowMethods:     []string{"GET", "POST", "PUT", "DELETE", "OPTIONS"},
		AllowHeaders:     []string{"Origin", "Content-Type", "Accept", "Authorization"},
		ExposeHeaders:    []string{"Content-Length"},
		AllowCredentials: true,
		MaxAge:           12 * time.Hour,
	}))

	v1 := r.Group("/api/v1")
	{
		// Public endpoints - login rate limited (2/sec, burst 5)
		v1.POST("/login/phone", middleware.RateLimit(2, 5), authH.PhoneLogin)
		// Internal callback - no rate limit (service-to-service)
		v1.POST("/internal/callback", recordH.Callback)

		// V3.0 internal API (called by Python AI layer)
		v1.GET("/internal/assets", internalH.ListAssets)
		v1.POST("/internal/assets", internalH.CreateAsset)
		v1.POST("/internal/assets/batch", internalH.BatchCreateAssets)
		v1.GET("/internal/characters", internalH.ListCharacters)
		v1.POST("/internal/characters", internalH.CreateCharacter)
		v1.POST("/internal/resume_pipeline", internalH.ResumePipeline)

		// Protected endpoints - write operations rate limited (5/sec, burst 10)
		protected := v1.Group("/")
		protected.Use(middleware.AuthMiddleware(cfg))
		{
			protected.GET("/user/profile", authH.GetProfile)
			protected.PUT("/user/profile", middleware.RateLimit(5, 10), authH.UpdateProfile)
			protected.GET("/records", recordH.List)
			protected.POST("/records", middleware.RateLimit(5, 10), recordH.Create)
			protected.DELETE("/records/:id", middleware.RateLimit(5, 10), recordH.Delete)
			protected.POST("/asr", middleware.RateLimit(5, 10), asrH.HandleASR)
			protected.GET("/cos/presigned-url", cosH.GetPresignedURL)

			// V3.0 HITL endpoints
			protected.POST("/hitl/respond", recordH.HITLRespond)
			protected.GET("/hitl/status/:recordId", recordH.HITLStatus)
		}
	}

	r.GET("/ping", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"message": "pong"})
	})

	r.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "ok"})
	})

	// H5 static file server - all non-API routes return SPA
	r.NoRoute(func(c *gin.Context) {
		path := c.Request.URL.Path
		// If it's a static resource (has extension), try to serve directly
		if strings.Contains(path, ".") {
			filePath := "./static" + path
			if _, err := os.Stat(filePath); err == nil {
				c.File(filePath)
				return
			}
		}
		// All other paths return index.html (SPA fallback)
		c.File("./static/index.html")
	})

	return r
}
