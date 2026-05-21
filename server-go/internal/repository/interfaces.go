package repository

import (
	"context"
	"time"

	"xiangyinben-go/ent"
)

type RecordRepository interface {
	Create(ctx context.Context, title, transcript, audioURL string, duration int, user *ent.User) (*ent.Record, error)
	GetByID(ctx context.Context, id int) (*ent.Record, error)
	GetByIDWithUser(ctx context.Context, id int) (*ent.Record, error)
	UpdateOneID(ctx context.Context, id int) *ent.RecordUpdateOne
	DeleteOneID(ctx context.Context, id int) error
	DeleteOne(ctx context.Context, rec *ent.Record) error
	CountByOpenID(ctx context.Context, openid string) (int, error)
	CountAll(ctx context.Context) (int, error)
	ListAll(ctx context.Context, limit, offset int) ([]*ent.Record, error)
	ListByOpenID(ctx context.Context, openid string, limit, offset int) ([]*ent.Record, error)
	ListPublicCompleted(ctx context.Context, excludeOpenID string, limit, offset int) ([]*ent.Record, error)
	DeleteStaleProcessing(ctx context.Context, before time.Time) (int, error)
}

type UserRepository interface {
	GetByOpenID(ctx context.Context, openid string) (*ent.User, error)
	GetByPhone(ctx context.Context, phone string) (*ent.User, error)
	Create(ctx context.Context, openid, phone, nickname, avatarURL string) (*ent.User, error)
	UpdateOneID(ctx context.Context, id int) *ent.UserUpdateOne
}

// CharacterRepository is the interface for character asset persistence (V3.0).
type CharacterRepository interface {
	Create(ctx context.Context, userID int, name, description string) (*ent.Character, error)
	GetByID(ctx context.Context, id int) (*ent.Character, error)
	ListByUserID(ctx context.Context, userID int) ([]*ent.Character, error)
	UpdateOneID(ctx context.Context, id int) *ent.CharacterUpdateOne
	DeleteOneID(ctx context.Context, id int) error
}

// AssetRepository is the interface for visual asset persistence (V3.0).
type AssetRepository interface {
	Create(ctx context.Context, userID int, assetType, description string) (*ent.Asset, error)
	GetByID(ctx context.Context, id int) (*ent.Asset, error)
	ListByUserID(ctx context.Context, userID int) ([]*ent.Asset, error)
	ListByUserIDAndType(ctx context.Context, userID int, assetType string) ([]*ent.Asset, error)
	UpdateOneID(ctx context.Context, id int) *ent.AssetUpdateOne
	DeleteOneID(ctx context.Context, id int) error
}
