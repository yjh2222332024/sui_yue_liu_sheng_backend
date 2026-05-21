package handler

import (
	"net/http"
	"xiangyinben-go/internal/service"

	"github.com/gin-gonic/gin"
)

type AuthHandler struct {
	service service.AuthServiceInterface
}

func NewAuthHandler(s service.AuthServiceInterface) *AuthHandler {
	return &AuthHandler{service: s}
}

// PhoneLogin handles phone number one-click login.
func (h *AuthHandler) PhoneLogin(c *gin.Context) {
	var input struct {
		Code            string `json:"code" binding:"required"`
		InheritRecordID int    `json:"inherit_record_id"`
	}

	if err := c.ShouldBindJSON(&input); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": "code is required"})
		return
	}

	res, err := h.service.PhoneLogin(c.Request.Context(), input.Code, input.InheritRecordID)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{"code": 0, "data": res})
}

func (h *AuthHandler) GetProfile(c *gin.Context) {
	openidRaw, _ := c.Get("user_openid")
	openid, ok := openidRaw.(string)
	if !ok {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "unauthorized"})
		return
	}
	res, err := h.service.GetProfile(c.Request.Context(), openid)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, gin.H{"code": 0, "data": res})
}

func (h *AuthHandler) UpdateProfile(c *gin.Context) {
	var input struct {
		Nickname  string `json:"nickname"`
		AvatarURL string `json:"avatar_url"`
	}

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
	res, err := h.service.UpdateProfile(c.Request.Context(), openid, input.Nickname, input.AvatarURL)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{"code": 0, "data": res})
}
