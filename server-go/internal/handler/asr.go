package handler

import (
	"net/http"
	"xiangyinben-go/internal/service"

	"github.com/gin-gonic/gin"
)

type ASRHandler struct {
	service service.ASRServiceInterface
}

func NewASRHandler(s service.ASRServiceInterface) *ASRHandler {
	return &ASRHandler{service: s}
}

func (h *ASRHandler) HandleASR(c *gin.Context) {
	var input struct {
		AudioData  string `json:"audioData"`
		EngineType string `json:"engineType"`
	}

	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid request"})
		return
	}

	result, err := h.service.Recognize(input.AudioData, input.EngineType)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{
		"Response": gin.H{
			"Result": result,
		},
	})
}
