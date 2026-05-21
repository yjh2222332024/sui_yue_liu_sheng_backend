package handler

import (
	"bytes"
	"io"
	"log/slog"
	"net/http"
	"strconv"
	"xiangyinben-go/internal/service"

	"github.com/gin-gonic/gin"
)

type RecordHandler struct {
	service service.RecordServiceInterface
	hitlSvc *service.HITLService
}

func NewRecordHandler(s service.RecordServiceInterface) *RecordHandler {
	return &RecordHandler{service: s}
}

func NewRecordHandlerWithHITL(s service.RecordServiceInterface, hitlSvc *service.HITLService) *RecordHandler {
	return &RecordHandler{service: s, hitlSvc: hitlSvc}
}

func (h *RecordHandler) Create(c *gin.Context) {
	var input service.CreateRecordInput

	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}

	openidRaw, _ := c.Get("user_openid")
	openid, ok := openidRaw.(string)
	if !ok {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "unauthorized"})
		return
	}
	res, err := h.service.Create(c.Request.Context(), openid, input)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{"code": 0, "data": res})
}

func (h *RecordHandler) List(c *gin.Context) {
	limit, _ := strconv.Atoi(c.DefaultQuery("limit", "10"))
	offset, _ := strconv.Atoi(c.DefaultQuery("offset", "0"))
	scope := c.Query("scope")
	openidRaw, _ := c.Get("user_openid")
	openid, ok := openidRaw.(string)
	if !ok {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "unauthorized"})
		return
	}

	res, err := h.service.List(c.Request.Context(), openid, scope, limit, offset)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{
		"code": 0,
		"data": gin.H{
			"items":  res,
			"limit":  limit,
			"offset": offset,
			"count":  len(res),
		},
	})
}

func (h *RecordHandler) Callback(c *gin.Context) {
	var input service.UpdateRecordCallbackInput

	bodyBytes, _ := io.ReadAll(c.Request.Body)
	c.Request.Body = io.NopCloser(bytes.NewBuffer(bodyBytes))
	slog.InfoContext(c.Request.Context(), "received callback", "body_length", len(bodyBytes))

	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}

	if err := h.service.UpdateFromCallback(c.Request.Context(), input); err != nil {
		slog.ErrorContext(c.Request.Context(), "callback processing failed", "error", err)
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{"code": 0, "status": "ok"})
}

func (h *RecordHandler) Delete(c *gin.Context) {
	id, _ := strconv.Atoi(c.Param("id"))
	openidRaw, _ := c.Get("user_openid")
	openid, ok := openidRaw.(string)
	if !ok {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "unauthorized"})
		return
	}

	if err := h.service.Delete(c.Request.Context(), id, openid); err != nil {
		c.JSON(http.StatusForbidden, gin.H{"code": 403, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{"code": 0, "message": "deleted"})
}

func (h *RecordHandler) HITLRespond(c *gin.Context) {
	var input service.HITLRespondInput
	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": err.Error()})
		return
	}
	openidRaw, _ := c.Get("user_openid")
	openid, ok := openidRaw.(string)
	if !ok {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "unauthorized"})
		return
	}
	if err := h.hitlSvc.RespondToHITL(c.Request.Context(), openid, input); err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "message": "pipeline resuming"})
}

func (h *RecordHandler) HITLStatus(c *gin.Context) {
	recordID, _ := strconv.Atoi(c.Param("recordId"))
	state, err := h.hitlSvc.GetHITLStatus(c.Request.Context(), recordID)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "data": state})
}
