package service

import (
	"context"
	"encoding/base64"
	"fmt"
	"strings"
	"xiangyinben-go/internal/config"
	"xiangyinben-go/internal/logger"

	asr "github.com/tencentcloud/tencentcloud-sdk-go/tencentcloud/asr/v20190614"
	"github.com/tencentcloud/tencentcloud-sdk-go/tencentcloud/common"
	"github.com/tencentcloud/tencentcloud-sdk-go/tencentcloud/common/profile"
)

type ASRService struct {
	client *asr.Client
	log    logger.Logger
}

func sanitize(val string) string {
	return strings.Trim(strings.TrimSpace(val), "\"'")
}

func NewASRService(cfg *config.Config, log logger.Logger) *ASRService {
	secretId := sanitize(cfg.TencentSecretID)
	secretKey := sanitize(cfg.TencentSecretKey)

	credential := common.NewCredential(secretId, secretKey)
	cpf := profile.NewClientProfile()
	cpf.HttpProfile.Endpoint = "asr.tencentcloudapi.com"
	client, err := asr.NewClient(credential, "ap-shanghai", cpf)
	if err != nil {
		log.ErrorContext(context.Background(), "failed to init ASR client", "error", err)
	}

	return &ASRService{client: client, log: log}
}

func (s *ASRService) Recognize(audioData, engineType string) (string, error) {
	if s.client == nil {
		return "", fmt.Errorf("ASR client not initialized")
	}

	cleanData := audioData
	if idx := strings.Index(cleanData, "base64,"); idx != -1 {
		cleanData = cleanData[idx+7:]
	}

	cleanData = strings.ReplaceAll(cleanData, "\n", "")
	cleanData = strings.ReplaceAll(cleanData, "\r", "")
	cleanData = strings.ReplaceAll(cleanData, " ", "")

	rawDecoded, err := base64.StdEncoding.DecodeString(cleanData)
	if err != nil {
		return "", fmt.Errorf("base64 decode failed: %w", err)
	}
	dataLen := int64(len(rawDecoded))

	if engineType == "" {
		engineType = "16k_zh"
	}

	request := asr.NewSentenceRecognitionRequest()
	request.EngSerViceType = common.StringPtr(engineType)
	request.SourceType = common.Uint64Ptr(1)
	request.VoiceFormat = common.StringPtr("wav")
	request.Data = common.StringPtr(cleanData)
	request.DataLen = common.Int64Ptr(dataLen)

	response, err := s.client.SentenceRecognition(request)
	if err != nil {
		return "", err
	}

	return *response.Response.Result, nil
}
