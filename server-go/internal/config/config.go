package config

import (
	"log"
	"os"

	"github.com/joho/godotenv"
)

type Config struct {
	Port              string
	DatabaseURL       string
	DBPath            string
	PythonBackendURL  string
	TencentSecretID   string
	TencentSecretKey  string
	COSSecretID       string
	COSSecretKey      string
	COSRegion         string
	COSBucket         string
	Environment       string
	// WeChat
	WeChatAppID     string
	WeChatAppSecret string
	// JWT (required - no fallback)
	JWTSecret string
	// CORS
	CORSOrigins string
}

func LoadConfig() *Config {
	// Load .env file
	if err := godotenv.Load(); err != nil {
		log.Println("Warning: .env file not found, using system environment variables")
	}

	return &Config{
		Port:              getEnv("PORT", "8081"),
		DatabaseURL:       os.Getenv("DATABASE_URL"),
		DBPath:            getEnv("DB_PATH", "xiangyinben.db"),
		PythonBackendURL:  os.Getenv("PYTHON_BACKEND_URL"),
		TencentSecretID:   os.Getenv("TENCENT_SECRET_ID"),
		TencentSecretKey:  os.Getenv("TENCENT_SECRET_KEY"),
		COSSecretID:       os.Getenv("COS_SECRET_ID"),
		COSSecretKey:      os.Getenv("COS_SECRET_KEY"),
		COSRegion:         os.Getenv("COS_REGION"),
		COSBucket:        os.Getenv("COS_BUCKET"),
		Environment:      getEnv("ENVIRONMENT", "development"),
		WeChatAppID:      os.Getenv("WECHAT_APPID"),
		WeChatAppSecret:  os.Getenv("WECHAT_APPSECRET"),
		JWTSecret:        os.Getenv("JWT_SECRET"),
		CORSOrigins:      getEnv("CORS_ORIGINS", "http://localhost:3000"),
	}
}

func getEnv(key, fallback string) string {
	if value, ok := os.LookupEnv(key); ok {
		return value
	}
	return fallback
}
