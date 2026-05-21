package service

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
	"time"
	"xiangyinben-go/ent"
	"xiangyinben-go/ent/schema"
	"xiangyinben-go/internal/config"
	"xiangyinben-go/internal/logger"
	"xiangyinben-go/internal/repository"
)

type RecordService struct {
	records repository.RecordRepository
	users   repository.UserRepository
	cos     COSServiceInterface
	cfg     *config.Config
	log     logger.Logger
}

func NewRecordService(records repository.RecordRepository, users repository.UserRepository, cosSvc COSServiceInterface, cfg *config.Config, log logger.Logger) *RecordService {
	return &RecordService{records: records, users: users, cos: cosSvc, cfg: cfg, log: log}
}

type CreateRecordInput struct {
	Title      string `json:"title"`
	Transcript string `json:"transcript"`
	Duration   int    `json:"duration"`
	AudioURL   string `json:"audio_url"`
}

// Create creates a record and triggers async AI analysis.
func (s *RecordService) Create(ctx context.Context, openid string, input CreateRecordInput) (*ent.Record, error) {
	u, err := s.users.GetByOpenID(ctx, openid)
	if err != nil {
		if ent.IsNotFound(err) {
			u, err = s.users.Create(ctx, openid, "", "phone user", "")
			if err != nil {
				return nil, fmt.Errorf("failed creating user: %w", err)
			}
		} else {
			return nil, fmt.Errorf("failed querying user: %w", err)
		}
	}

	res, err := s.records.Create(ctx, input.Title, input.Transcript, input.AudioURL, input.Duration, u)
	if err != nil {
		return nil, fmt.Errorf("failed saving record: %w", err)
	}

	go s.TriggerAIAnalysis(res.ID, res.Transcript, res.AudioURL, res.Duration)

	return res, nil
}

func (s *RecordService) TriggerAIAnalysis(recordID int, text string, audioURL string, duration int) {
	defer func() {
		if r := recover(); r != nil {
			s.log.ErrorContext(context.Background(), "panic in TriggerAIAnalysis", "record_id", recordID, "panic", r)
		}
	}()

	payload, _ := json.Marshal(map[string]any{
		"record_id": recordID,
		"text":      text,
		"audio_url": audioURL,
		"duration":  duration,
	})

	_, err := http.Post(s.cfg.PythonBackendURL, "application/json", bytes.NewBuffer(payload))
	if err != nil {
		s.log.ErrorContext(context.Background(), "failed to trigger AI task", "record_id", recordID, "error", err)
	}
}

// List returns records based on scope.
// scope: "mine" = current user's records, "public" = other users' completed records, default = current user's records.
func (s *RecordService) List(ctx context.Context, openid string, scope string, limit, offset int) ([]*ent.Record, error) {
	var res []*ent.Record
	var err error

	switch scope {
	case "mine":
		res, err = s.records.ListByOpenID(ctx, openid, limit, offset)
	case "public":
		res, err = s.records.ListPublicCompleted(ctx, openid, limit, offset)
	default:
		res, err = s.records.ListByOpenID(ctx, openid, limit, offset)
	}

	if err != nil {
		return nil, fmt.Errorf("failed listing records: %w", err)
	}

	processCoverImages(res)
	return res, nil
}

type UpdateRecordCallbackInput struct {
	ID             int                    `json:"id"`
	RecordID       int                    `json:"record_id"`
	Title          string                 `json:"title"`
	Summary        string                 `json:"summary"`
	VideoPrompt    string                 `json:"video_prompt"`
	VideoURL       string                 `json:"video_url"`
	CoverURL       string                 `json:"cover_url"`
	ImageURLs      []string               `json:"image_urls"`
	Storyboard     []schema.Storyshot     `json:"storyboard"`
	Tags           []string               `json:"tags"`
	Status         string                 `json:"status"`
	Progress       int                    `json:"progress"`
	ApiCallCount   int                    `json:"api_call_count"`
	GenerationCost float64                `json:"generation_cost"`
	Duration       int                    `json:"duration"`
	// V3.0 Agentic fields
	HitlState       *map[string]any `json:"hitl_state"`
	CharacterID     int             `json:"character_id"`
	PipelineVersion string          `json:"pipeline_version"`
}

// UpdateFromCallback handles callback updates from the Python backend.
func (s *RecordService) UpdateFromCallback(ctx context.Context, input UpdateRecordCallbackInput) error {
	if input.ID == 0 && input.RecordID != 0 {
		input.ID = input.RecordID
	}

	rec, err := s.findRecordForUpdate(ctx, input.ID)
	if err != nil {
		return err
	}
	if rec == nil {
		return nil
	}

	if input.Status == StatusFailed {
		return s.records.DeleteOne(ctx, rec)
	}

	updater := rec.Update()
	applyCallbackFields(updater, input)

	_, err = updater.Save(ctx)
	if err != nil {
		return fmt.Errorf("failed updating record: %w", err)
	}

	if input.VideoURL != "" && input.Status == StatusCompleted {
		go s.HandleMediaPersistence(input.ID, input.VideoURL, input.ImageURLs)
	}
	return nil
}

func (s *RecordService) findRecordForUpdate(ctx context.Context, id int) (*ent.Record, error) {
	for i := 0; i < 3; i++ {
		rec, err := s.records.GetByID(ctx, id)
		if err == nil {
			return rec, nil
		}
		if ent.IsNotFound(err) {
			s.log.InfoContext(ctx, "record not found, retrying", "record_id", id, "attempt", i+1)
			time.Sleep(500 * time.Millisecond)
			continue
		}
		return nil, fmt.Errorf("failed getting record: %w", err)
	}

	count, _ := s.records.CountAll(ctx)
	s.log.WarnContext(ctx, "record not found after retries", "record_id", id, "total_records", count)
	return nil, nil
}

func applyCallbackFields(updater *ent.RecordUpdateOne, input UpdateRecordCallbackInput) {
	if input.Summary != "" { updater.SetSummary(input.Summary) }
	if input.VideoURL != "" { updater.SetVideoURL(input.VideoURL) }
	if len(input.Storyboard) > 0 { updater.SetStoryboard(input.Storyboard) }
	if input.CoverURL != "" { updater.SetImageUrls([]string{input.CoverURL}) }
	if input.Status != "" { updater.SetStatus(input.Status) }
	if input.Title != "" { updater.SetTitle(input.Title) }
	if input.Duration > 0 { updater.SetDuration(input.Duration) }
	updater.SetProgress(input.Progress)
	if input.ApiCallCount > 0 { updater.SetAPICallCount(input.ApiCallCount) }
	if input.GenerationCost > 0 { updater.SetGenerationCost(input.GenerationCost) }
	// V3.0 Agentic fields
	if input.HitlState != nil { updater.SetHitlState(*input.HitlState) }
	if input.PipelineVersion != "" { updater.SetPipelineVersion(input.PipelineVersion) }
}

func (s *RecordService) HandleMediaPersistence(recordID int, vURL string, iURLs []string) {
	defer func() {
		if r := recover(); r != nil {
			s.log.ErrorContext(context.Background(), "panic in HandleMediaPersistence", "record_id", recordID, "panic", r)
		}
	}()

	ctx := context.Background()
	rec, _ := s.records.GetByID(ctx, recordID)
	if rec == nil {
		return
	}

	s.log.InfoContext(ctx, "starting media persistence", "record_id", recordID)
	finalVideoURL, err := s.cos.UploadFromURL(ctx, vURL, "records/video")
	if err != nil {
		s.log.ErrorContext(ctx, "video persistence failed", "record_id", recordID, "error", err)
		return
	}

	finalImageURL := finalVideoURL + "?vframe/jpg/offset/0"
	if len(iURLs) > 0 && iURLs[0] != "" && !strings.Contains(iURLs[0], "?vframe") {
		u, err := s.cos.UploadFromURL(ctx, iURLs[0], "records/image")
		if err == nil {
			finalImageURL = u
		}
	}

	existingImages := rec.ImageUrls
	if len(existingImages) > 0 && existingImages[0] != "" {
		finalImageURL = existingImages[0]
	}

	err = s.records.UpdateOneID(ctx, recordID).
		SetVideoURL(finalVideoURL).
		SetImageUrls([]string{finalImageURL}).
		Exec(ctx)

	if err != nil {
		s.log.ErrorContext(ctx, "database update failed during persistence", "record_id", recordID, "error", err)
	} else {
		s.log.InfoContext(ctx, "media persistence completed", "record_id", recordID)
	}
}

func (s *RecordService) Delete(ctx context.Context, id int, openid string) error {
	rec, err := s.records.GetByIDWithUser(ctx, id)
	if err != nil { return err }
	if rec.Edges.User != nil && rec.Edges.User.Openid != openid {
		return fmt.Errorf("forbidden")
	}
	return s.records.DeleteOneID(ctx, id)
}

func (s *RecordService) StartCleanupWorker(interval, timeout time.Duration) {
	go func() {
		ticker := time.NewTicker(interval)
		for range ticker.C {
			threshold := time.Now().Add(-timeout)
			s.records.DeleteStaleProcessing(context.Background(), threshold)
		}
	}()
}

// processCoverImages post-processes cover images from storyboard or video frames.
func processCoverImages(records []*ent.Record) {
	for i := range records {
		if len(records[i].Storyboard) > 0 {
			firstShot := records[i].Storyboard[0]
			if firstShot.ImageURL != "" {
				records[i].ImageUrls = []string{firstShot.ImageURL}
			} else if firstShot.VideoURL != "" {
				records[i].ImageUrls = []string{firstShot.VideoURL + "?vframe/jpg/offset/0"}
			}
		}
		if len(records[i].ImageUrls) == 0 {
			if records[i].VideoURL != "" {
				records[i].ImageUrls = []string{records[i].VideoURL + "?vframe/jpg/offset/0"}
			} else {
				records[i].ImageUrls = []string{"https://img.js.design/assets/smartFill/img442164da7adb58.jpg"}
			}
		}
	}
}
