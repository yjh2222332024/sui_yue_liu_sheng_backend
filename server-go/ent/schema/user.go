package schema

import (
	"time"

	"entgo.io/ent"
	"entgo.io/ent/schema/edge"
	"entgo.io/ent/schema/field"
)

// User is the user model.
type User struct {
	ent.Schema
}

func (User) Fields() []ent.Field {
	return []ent.Field{
		field.String("openid").Unique(),           // WeChat OpenID
		field.String("nickname").Optional(),       // Nickname
		field.String("avatar_url").Optional(),     // Avatar URL
		field.String("phone").Unique().Optional(), // Phone number
		field.Int("xp").Default(0),               // Experience points
		field.Int("level").Default(1),            // Level
		field.Time("created_at").Default(time.Now).Immutable(),
	}
}

func (User) Edges() []ent.Edge {
	return []ent.Edge{
		edge.To("records", Record.Type),       // User has many records
		edge.To("characters", Character.Type), // User's character assets
		edge.To("assets", Asset.Type),         // User's visual assets
	}
}
