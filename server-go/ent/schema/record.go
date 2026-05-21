package schema

import (
	"time"

	"entgo.io/ent"
	"entgo.io/ent/schema/edge"
	"entgo.io/ent/schema/field"
)

// Record holds the schema definition for the Record entity.
type Record struct {
	ent.Schema
}

// Fields of the Record.
func (Record) Fields() []ent.Field {
	return []ent.Field{
		// Basic info
		field.String("title").
			Default("untitled"),
		field.Text("transcript").
			Optional().
			Comment("ASR transcribed text"),
		field.Text("summary").
			Optional().
			Comment("AI-generated summary"),
		field.Text("video_prompt").
			Optional().
			Comment("AI-generated video prompt"),

		// Media assets
		field.String("audio_url").
			Optional().
			Comment("Audio COS URL"),
		field.String("video_url").
			Optional().
			Comment("Final generated video URL"),
		field.JSON("image_urls", []string{}).
			Optional().
			Comment("Cover/storyboard image URL array"),

		// Storyboard data (V2.0)
		field.JSON("storyboard", []Storyshot{}).
			Optional().
			Comment("Storyboard shots array (12 shots)"),
		field.Int("progress").
			Default(0).
			Comment("Generation progress 0-100"),
		field.String("ai_engine").
			Default("zhipu").
			Comment("AI engine type: zhipu/seedance"),
		field.String("mood").
			Default("peaceful").
			Comment("Video mood: peaceful/nostalgic/melancholy/joyful"),
		field.String("dialect").
			Default("mandarin").
			Comment("Dialect type: mandarin/cantonese/sichuan/northeast"),
		field.Float("generation_cost").
			Default(0.0).
			Comment("Generation cost (yuan)"),
		field.Int("api_call_count").
			Default(0).
			Comment("API call count"),

		// Metadata
		field.JSON("tags", []string{}).
			Optional().
			Comment("Tag array"),
		field.Int("duration").
			Default(0).
			Comment("Video duration (seconds)"),
		field.String("status").
			Default("pending").
			Comment("Status: pending/processing/completed/failed"),
		field.Int("ai_retry_count").
			Default(0).
			Comment("AI retry count"),

		// Agentic Memory Engine (V3.0)
		field.JSON("hitl_state", map[string]interface{}{}).
			Optional().
			Comment("HITL state: {type, pending_at, data}"),
		field.Text("companion_context").
			Optional().
			Comment("Companion dialog context JSON"),
		field.String("pipeline_version").
			Default("v2.3").
			Comment("Pipeline version: v2.3(legacy) / v3.0(agentic)"),
		field.JSON("companion_messages", []map[string]interface{}{}).
			Optional().
			Comment("Companion multi-turn dialog history"),

		field.Time("created_at").
			Default(time.Now).
			Immutable().
			Comment("Created at"),
		field.Time("updated_at").
			Default(time.Now).
			UpdateDefault(time.Now).
			Comment("Updated at"),
	}
}

// Storyshot represents a single storyboard shot (V2.0).
type Storyshot struct {
	ID               int     `json:"id"`
	Type             string  `json:"type"`               // image or video
	Duration         float64 `json:"duration"`           // duration (seconds)
	ContentDesc      string  `json:"content_desc"`       // content description
	CameraMovement   string  `json:"camera_movement"`    // camera movement type
	Prompt           string  `json:"prompt"`             // AI prompt (English)
	ImageURL         string  `json:"image_url"`          // generated image URL
	VideoURL         string  `json:"video_url"`          // generated video URL
	GenerationStatus string  `json:"generation_status"`  // pending/generating/completed/failed
	TransitionType   string  `json:"transition_type"`    // cut/dissolve/motion (V3.0)
	FirstFrameURL    string  `json:"first_frame_url"`    // first frame URL (V3.0)
	LastFrameURL     string  `json:"last_frame_url"`     // last frame URL (V3.0)
	TransitionClipURL string `json:"transition_clip_url"` // generated transition clip URL (V3.0)
}

// Edges of the Record.
func (Record) Edges() []ent.Edge {
	return []ent.Edge{
		edge.From("user", User.Type).
			Ref("records").
			Unique(),
		edge.From("character", Character.Type).
			Ref("records").
			Unique(),
	}
}
