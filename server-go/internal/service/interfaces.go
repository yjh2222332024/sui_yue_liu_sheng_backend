package service

import (
	"context"
	"xiangyinben-go/ent"
)

// AuthServiceInterface defines the auth service contract.
type AuthServiceInterface interface {
	PhoneLogin(ctx context.Context, code string, inheritRecordID int) (map[string]interface{}, error)
	GetProfile(ctx context.Context, openid string) (map[string]interface{}, error)
	UpdateProfile(ctx context.Context, openid, nickname, avatarURL string) (*ent.User, error)
}

// RecordServiceInterface defines the record service contract.
type RecordServiceInterface interface {
	Create(ctx context.Context, openid string, input CreateRecordInput) (*ent.Record, error)
	List(ctx context.Context, openid string, scope string, limit, offset int) ([]*ent.Record, error)
	UpdateFromCallback(ctx context.Context, input UpdateRecordCallbackInput) error
	Delete(ctx context.Context, id int, openid string) error
}

// COSServiceInterface defines the COS service contract.
type COSServiceInterface interface {
	GetPresignedURL(ctx context.Context, filename, method string) (map[string]string, error)
	UploadFromURL(ctx context.Context, targetURL, folder string) (string, error)
	MergeAudioVideo(ctx context.Context, videoURL, audioURL, folder string) (string, error)
}

// ASRServiceInterface defines the ASR service contract.
type ASRServiceInterface interface {
	Recognize(audioData, engineType string) (string, error)
}
