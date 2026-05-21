package main

import (
	"log"
	"time"
	"xiangyinben-go/internal/config"
	"xiangyinben-go/internal/db"
	"xiangyinben-go/internal/handler"
	"xiangyinben-go/internal/logger"
	"xiangyinben-go/internal/repository"
	"xiangyinben-go/internal/router"
	"xiangyinben-go/internal/service"
)

func main() {
	// 1. Load config
	cfg := config.LoadConfig()

	// 2. Init database
	client := db.NewClient(cfg)
	defer client.Close()

	// 3. Init repositories and services
	appLog := logger.New()
	recordRepo := repository.NewEntRecordRepository(client)
	userRepo := repository.NewEntUserRepository(client)
	characterRepo := repository.NewEntCharacterRepository(client)
	assetRepo := repository.NewEntAssetRepository(client)
	cosSvc := service.NewCOSService(cfg)
	recordSvc := service.NewRecordService(recordRepo, userRepo, cosSvc, cfg, appLog)
	asrSvc := service.NewASRService(cfg, appLog)
	authSvc := service.NewAuthService(userRepo, recordRepo, cfg, appLog)
	hitlSvc := service.NewHITLService(recordRepo, cfg)
	assetSvc := service.NewInternalAssetService(characterRepo, assetRepo)

	// 4. Start background cleanup worker
	recordSvc.StartCleanupWorker(5*time.Minute, 10*time.Minute)

	// 5. Init handlers
	authH := handler.NewAuthHandler(authSvc)
	recordH := handler.NewRecordHandlerWithHITL(recordSvc, hitlSvc)
	asrH := handler.NewASRHandler(asrSvc)
	cosH := handler.NewCOSHandler(cosSvc)
	internalH := handler.NewInternalHandler(assetSvc, hitlSvc)

	// 6. Init router and start server
	r := router.NewRouter(cfg, authH, recordH, asrH, cosH, internalH)

	if cfg.JWTSecret == "" {
		log.Println("JWT_SECRET not configured - running in dev mode (no auth)")
	}
	log.Printf("Server starting on %s, Env: %s", cfg.Port, cfg.Environment)
	if err := r.Run(":" + cfg.Port); err != nil {
		log.Fatalf("Server failed to start: %v", err)
	}
}
