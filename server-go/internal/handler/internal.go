package handler

import (
	"net/http"
	"strconv"
	"xiangyinben-go/internal/service"

	"github.com/gin-gonic/gin"
)

// InternalHandler handles internal API calls from the Python AI layer.
type InternalHandler struct {
	assetSvc *service.InternalAssetService
	hitlSvc  *service.HITLService
}

func NewInternalHandler(assetSvc *service.InternalAssetService, hitlSvc *service.HITLService) *InternalHandler {
	return &InternalHandler{assetSvc: assetSvc, hitlSvc: hitlSvc}
}

func (h *InternalHandler) ListAssets(c *gin.Context) {
	userID, _ := strconv.Atoi(c.Query("user_id"))
	assets, err := h.assetSvc.ListAssetsByUserID(c.Request.Context(), userID)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "data": gin.H{"assets": assets}})
}

func (h *InternalHandler) ListCharacters(c *gin.Context) {
	userID, _ := strconv.Atoi(c.Query("user_id"))
	characters, err := h.assetSvc.ListCharactersByUserID(c.Request.Context(), userID)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "data": gin.H{"characters": characters}})
}

func (h *InternalHandler) CreateAsset(c *gin.Context) {
	var input struct {
		UserID      int    `json:"user_id" binding:"required"`
		AssetType   string `json:"asset_type" binding:"required"`
		Description string `json:"description" binding:"required"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}
	asset, err := h.assetSvc.CreateAsset(c.Request.Context(), input.UserID, input.AssetType, input.Description)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "data": asset})
}

func (h *InternalHandler) CreateCharacter(c *gin.Context) {
	var input struct {
		UserID      int    `json:"user_id" binding:"required"`
		Name        string `json:"name" binding:"required"`
		Description string `json:"description"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}
	character, err := h.assetSvc.CreateCharacter(c.Request.Context(), input.UserID, input.Name, input.Description)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "data": character})
}

func (h *InternalHandler) BatchCreateAssets(c *gin.Context) {
	var input struct {
		UserID   int                      `json:"user_id" binding:"required"`
		RecordID int                      `json:"record_id"`
		Assets   []map[string]interface{} `json:"assets" binding:"required"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}
	for _, a := range input.Assets {
		assetType, _ := a["type"].(string)
		description, _ := a["description"].(string)
		if assetType != "" && description != "" {
			h.assetSvc.CreateAsset(c.Request.Context(), input.UserID, assetType, description)
		}
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "message": "assets created"})
}

func (h *InternalHandler) ResumePipeline(c *gin.Context) {
	var input struct {
		RecordID   int                    `json:"record_id" binding:"required"`
		HITLType   string                 `json:"hitl_type"`
		Approved   bool                   `json:"approved"`
		Response   map[string]interface{} `json:"response"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}
	err := h.hitlSvc.ResumePipeline(c.Request.Context(), input.RecordID, input.Approved, input.Response)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "status": "resuming"})
}
