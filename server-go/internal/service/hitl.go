package service

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
	"xiangyinben-go/ent"
	"xiangyinben-go/internal/config"
	"xiangyinben-go/internal/repository"
)

// HITLRespondInput represents the user's HITL review response.
type HITLRespondInput struct {
	RecordID int                    `json:"record_id" binding:"required"`
	HITLType string                 `json:"hitl_type" binding:"required"`
	Approved bool                   `json:"approved"`
	Response map[string]interface{} `json:"response"`
}

// HITLService handles human-in-the-loop operations.
type HITLService struct {
	records repository.RecordRepository
	cfg     *config.Config
}

func NewHITLService(records repository.RecordRepository, cfg *config.Config) *HITLService {
	return &HITLService{records: records, cfg: cfg}
}

// RespondToHITL processes the user's HITL review response and resumes the pipeline.
func (s *HITLService) RespondToHITL(ctx context.Context, openid string, input HITLRespondInput) error {
	rec, err := s.records.GetByID(ctx, input.RecordID)
	if err != nil {
		return fmt.Errorf("record not found: %w", err)
	}

	if rec.HitlState == nil {
		return fmt.Errorf("no HITL pending for this record")
	}

	payload, _ := json.Marshal(map[string]any{
		"record_id": input.RecordID,
		"hitl_type": input.HITLType,
		"approved":  input.Approved,
		"response":  input.Response,
	})

	resumeURL := strings.Replace(s.cfg.PythonBackendURL, "/trigger_analysis", "/resume_pipeline", 1)
	resp, err := http.Post(resumeURL, "application/json", bytes.NewBuffer(payload))
	if err != nil {
		return fmt.Errorf("failed to resume pipeline: %w", err)
	}
	defer resp.Body.Close()

	s.records.UpdateOneID(ctx, input.RecordID).
		SetHitlState(nil).
		SetStatus(StatusProcessing).
		SetProgress(50).
		Exec(ctx)

	return nil
}

// GetHITLStatus returns the HITL state for a record.
func (s *HITLService) GetHITLStatus(ctx context.Context, id int) (map[string]any, error) {
	rec, err := s.records.GetByID(ctx, id)
	if err != nil {
		return nil, fmt.Errorf("record not found: %w", err)
	}
	if rec.HitlState == nil {
		return nil, nil
	}
	return rec.HitlState, nil
}

// ResumePipeline resumes the pipeline (internal call).
func (s *HITLService) ResumePipeline(ctx context.Context, recordID int, approved bool, response map[string]any) error {
	payload, _ := json.Marshal(map[string]any{
		"record_id": recordID,
		"approved":  approved,
		"response":  response,
	})

	resumeURL := strings.Replace(s.cfg.PythonBackendURL, "/trigger_analysis", "/resume_pipeline", 1)
	resp, err := http.Post(resumeURL, "application/json", bytes.NewBuffer(payload))
	if err != nil {
		return fmt.Errorf("failed to resume pipeline: %w", err)
	}
	defer resp.Body.Close()

	s.records.UpdateOneID(ctx, recordID).
		SetHitlState(nil).
		SetStatus(StatusProcessing).
		SetProgress(50).
		Exec(ctx)

	return nil
}

// InternalAssetService handles internal asset operations (called by Python).
type InternalAssetService struct {
	characters repository.CharacterRepository
	assets     repository.AssetRepository
}

func NewInternalAssetService(characters repository.CharacterRepository, assets repository.AssetRepository) *InternalAssetService {
	return &InternalAssetService{characters: characters, assets: assets}
}

func (s *InternalAssetService) ListAssetsByUserID(ctx context.Context, userID int) ([]*ent.Asset, error) {
	return s.assets.ListByUserID(ctx, userID)
}

func (s *InternalAssetService) ListCharactersByUserID(ctx context.Context, userID int) ([]*ent.Character, error) {
	return s.characters.ListByUserID(ctx, userID)
}

func (s *InternalAssetService) CreateAsset(ctx context.Context, userID int, assetType, description string) (*ent.Asset, error) {
	return s.assets.Create(ctx, userID, assetType, description)
}

func (s *InternalAssetService) CreateCharacter(ctx context.Context, userID int, name, description string) (*ent.Character, error) {
	return s.characters.Create(ctx, userID, name, description)
}
