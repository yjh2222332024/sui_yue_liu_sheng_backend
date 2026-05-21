package schema

import (
	"time"

	"entgo.io/ent"
	"entgo.io/ent/schema/edge"
	"entgo.io/ent/schema/field"
)

// Asset is the dynamic asset model for reusable visual elements (clothing, environment, objects, etc.).
type Asset struct {
	ent.Schema
}

func (Asset) Fields() []ent.Field {
	return []ent.Field{
		field.String("asset_type").
			Comment("Type: clothing/environment/object/era/location"),
		field.Text("description").
			Comment("Asset description"),
		field.Text("visual_seed").
			Optional().
			Comment("AI visual seed (for consistent visual reference)"),
		field.String("image_url").
			Optional().
			Comment("User-uploaded or AI-generated reference image"),
		field.JSON("tags", []string{}).
			Optional().
			Comment("Auto-generated tags"),
		field.Int("confidence").
			Default(0).
			Comment("AI extraction confidence (0-100)"),
		field.Time("created_at").
			Default(time.Now).
			Immutable(),
	}
}

func (Asset) Edges() []ent.Edge {
	return []ent.Edge{
		edge.From("user", User.Type).
			Ref("assets").
			Unique(),
		edge.To("characters", Character.Type),
	}
}
