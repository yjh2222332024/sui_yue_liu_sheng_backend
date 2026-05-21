package handler

import (
	"net/http"
	"xiangyinben-go/internal/service"

	"github.com/gin-gonic/gin"
)

type COSHandler struct {
	service service.COSServiceInterface
}

func NewCOSHandler(s service.COSServiceInterface) *COSHandler {
	return &COSHandler{service: s}
}

func (h *COSHandler) GetPresignedURL(c *gin.Context) {
	filename := c.Query("filename")
	method := c.DefaultQuery("method", "PUT")

	if filename == "" {
		c.JSON(http.StatusBadRequest, gin.H{"code": 400, "error": "filename is required"})
		return
	}

	res, err := h.service.GetPresignedURL(c.Request.Context(), filename, method)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"code": 500, "error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, gin.H{"code": 0, "data": res})
}
