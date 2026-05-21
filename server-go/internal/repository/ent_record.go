package repository

import (
	"context"
	"time"

	"xiangyinben-go/ent"
	"xiangyinben-go/ent/record"
	"xiangyinben-go/ent/user"
)

type EntRecordRepository struct {
	client *ent.Client
}

func NewEntRecordRepository(client *ent.Client) *EntRecordRepository {
	return &EntRecordRepository{client: client}
}

func (r *EntRecordRepository) Create(ctx context.Context, title, transcript, audioURL string, duration int, u *ent.User) (*ent.Record, error) {
	return r.client.Record.Create().
		SetTitle(title).
		SetTranscript(transcript).
		SetDuration(duration).
		SetAudioURL(audioURL).
		SetStatus("processing").
		SetUser(u).
		Save(ctx)
}

func (r *EntRecordRepository) GetByID(ctx context.Context, id int) (*ent.Record, error) {
	return r.client.Record.Get(ctx, id)
}

func (r *EntRecordRepository) GetByIDWithUser(ctx context.Context, id int) (*ent.Record, error) {
	return r.client.Record.Query().Where(record.IDEQ(id)).WithUser().Only(ctx)
}

func (r *EntRecordRepository) UpdateOneID(ctx context.Context, id int) *ent.RecordUpdateOne {
	return r.client.Record.UpdateOneID(id)
}

func (r *EntRecordRepository) DeleteOneID(ctx context.Context, id int) error {
	return r.client.Record.DeleteOneID(id).Exec(ctx)
}

func (r *EntRecordRepository) DeleteOne(ctx context.Context, rec *ent.Record) error {
	return r.client.Record.DeleteOne(rec).Exec(ctx)
}

func (r *EntRecordRepository) CountByOpenID(ctx context.Context, openid string) (int, error) {
	return r.client.Record.Query().
		Where(record.HasUserWith(user.OpenidEQ(openid))).
		Count(ctx)
}

func (r *EntRecordRepository) CountAll(ctx context.Context) (int, error) {
	return r.client.Record.Query().Count(ctx)
}

func (r *EntRecordRepository) ListAll(ctx context.Context, limit, offset int) ([]*ent.Record, error) {
	return r.client.Record.Query().
		Order(ent.Desc(record.FieldCreatedAt)).
		Limit(limit).
		Offset(offset).
		All(ctx)
}

func (r *EntRecordRepository) ListByOpenID(ctx context.Context, openid string, limit, offset int) ([]*ent.Record, error) {
	return r.client.Record.Query().
		Where(record.HasUserWith(user.OpenidEQ(openid))).
		Order(ent.Desc(record.FieldCreatedAt)).
		Limit(limit).
		Offset(offset).
		All(ctx)
}

func (r *EntRecordRepository) ListPublicCompleted(ctx context.Context, excludeOpenID string, limit, offset int) ([]*ent.Record, error) {
	return r.client.Record.Query().
		Where(
			record.StatusEQ("completed"),
			record.Not(record.HasUserWith(user.OpenidEQ(excludeOpenID))),
		).
		Order(ent.Desc(record.FieldCreatedAt)).
		Limit(limit).
		Offset(offset).
		All(ctx)
}

func (r *EntRecordRepository) DeleteStaleProcessing(ctx context.Context, before time.Time) (int, error) {
	return r.client.Record.Delete().
		Where(record.StatusEQ("processing"), record.CreatedAtLT(before)).
		Exec(ctx)
}
