package repository

import (
	"context"

	"xiangyinben-go/ent"
	"xiangyinben-go/ent/character"
	"xiangyinben-go/ent/user"
)

type EntCharacterRepository struct {
	client *ent.Client
}

func NewEntCharacterRepository(client *ent.Client) *EntCharacterRepository {
	return &EntCharacterRepository{client: client}
}

func (r *EntCharacterRepository) Create(ctx context.Context, userID int, name, description string) (*ent.Character, error) {
	u, err := r.client.User.Get(ctx, userID)
	if err != nil {
		return nil, err
	}
	return r.client.Character.Create().
		SetName(name).
		SetDescription(description).
		SetUser(u).
		Save(ctx)
}

func (r *EntCharacterRepository) GetByID(ctx context.Context, id int) (*ent.Character, error) {
	return r.client.Character.Get(ctx, id)
}

func (r *EntCharacterRepository) ListByUserID(ctx context.Context, userID int) ([]*ent.Character, error) {
	return r.client.Character.Query().
		Where(character.HasUserWith(user.IDEQ(userID))).
		All(ctx)
}

func (r *EntCharacterRepository) UpdateOneID(ctx context.Context, id int) *ent.CharacterUpdateOne {
	return r.client.Character.UpdateOneID(id)
}

func (r *EntCharacterRepository) DeleteOneID(ctx context.Context, id int) error {
	return r.client.Character.DeleteOneID(id).Exec(ctx)
}
