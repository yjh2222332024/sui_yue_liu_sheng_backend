package repository

import (
	"context"

	"xiangyinben-go/ent"
	"xiangyinben-go/ent/user"
)

type EntUserRepository struct {
	client *ent.Client
}

func NewEntUserRepository(client *ent.Client) *EntUserRepository {
	return &EntUserRepository{client: client}
}

func (r *EntUserRepository) GetByOpenID(ctx context.Context, openid string) (*ent.User, error) {
	return r.client.User.Query().Where(user.OpenidEQ(openid)).First(ctx)
}

func (r *EntUserRepository) GetByPhone(ctx context.Context, phone string) (*ent.User, error) {
	return r.client.User.Query().Where(user.PhoneEQ(phone)).First(ctx)
}

func (r *EntUserRepository) Create(ctx context.Context, openid, phone, nickname, avatarURL string) (*ent.User, error) {
	return r.client.User.Create().
		SetOpenid(openid).
		SetPhone(phone).
		SetNickname(nickname).
		SetAvatarURL(avatarURL).
		Save(ctx)
}

func (r *EntUserRepository) UpdateOneID(ctx context.Context, id int) *ent.UserUpdateOne {
	return r.client.User.UpdateOneID(id)
}
