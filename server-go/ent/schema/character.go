package schema

import (
	"time"

	"entgo.io/ent"
	"entgo.io/ent/schema/edge"
	"entgo.io/ent/schema/field"
)

// Character is the character asset model for consistent cross-shot character appearance.
type Character struct {
	ent.Schema
}

func (Character) Fields() []ent.Field {
	return []ent.Field{
		field.String("name").
			Comment("Character name"),
		field.Text("description").
			Optional().
			Comment("Character text description"),
		field.Text("character_seed").
			Optional().
			Comment("AI character seed (50-80 char physical features)"),
		field.Text("env_seed").
			Optional().
			Comment("AI environment seed"),
		field.JSON("reference_image_urls", []string{}).
			Optional().
			Comment("User-uploaded reference photo URL list"),
		field.JSON("tags", []string{}).
			Optional().
			Comment("Auto-generated tags: clothing style, era, region, etc."),
		field.Float("consistency_score").
			Default(0.0).
			Comment("Cross-shot consistency score (0-1)"),
		field.Int("usage_count").
			Default(0).
			Comment("Number of times used"),
		field.Time("created_at").
			Default(time.Now).
			Immutable(),
		field.Time("updated_at").
			Default(time.Now).
			UpdateDefault(time.Now),
	}
}

func (Character) Edges() []ent.Edge {
	return []ent.Edge{
		edge.From("user", User.Type).
			Ref("characters").
			Unique(),
		edge.To("records", Record.Type),
	}
}
