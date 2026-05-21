package repository

import (
	"context"

	"xiangyinben-go/ent"
	"xiangyinben-go/ent/asset"
	"xiangyinben-go/ent/user"
)

type EntAssetRepository struct {
	client *ent.Client
}

func NewEntAssetRepository(client *ent.Client) *EntAssetRepository {
	return &EntAssetRepository{client: client}
}

func (r *EntAssetRepository) Create(ctx context.Context, userID int, assetType, description string) (*ent.Asset, error) {
	u, err := r.client.User.Get(ctx, userID)
	if err != nil {
		return nil, err
	}
	return r.client.Asset.Create().
		SetAssetType(assetType).
		SetDescription(description).
		SetUser(u).
		Save(ctx)
}

func (r *EntAssetRepository) GetByID(ctx context.Context, id int) (*ent.Asset, error) {
	return r.client.Asset.Get(ctx, id)
}

func (r *EntAssetRepository) ListByUserID(ctx context.Context, userID int) ([]*ent.Asset, error) {
	return r.client.Asset.Query().
		Where(asset.HasUserWith(user.IDEQ(userID))).
		All(ctx)
}

func (r *EntAssetRepository) ListByUserIDAndType(ctx context.Context, userID int, assetType string) ([]*ent.Asset, error) {
	return r.client.Asset.Query().
		Where(
			asset.HasUserWith(user.IDEQ(userID)),
			asset.AssetTypeEQ(assetType),
		).
		All(ctx)
}

func (r *EntAssetRepository) UpdateOneID(ctx context.Context, id int) *ent.AssetUpdateOne {
	return r.client.Asset.UpdateOneID(id)
}

func (r *EntAssetRepository) DeleteOneID(ctx context.Context, id int) error {
	return r.client.Asset.DeleteOneID(id).Exec(ctx)
}
