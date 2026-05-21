package service

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
	"time"
	"xiangyinben-go/ent"
	"xiangyinben-go/internal/config"
	"xiangyinben-go/internal/logger"
	"xiangyinben-go/internal/repository"

	"github.com/golang-jwt/jwt/v5"
)

type AuthService struct {
	users   repository.UserRepository
	records repository.RecordRepository
	cfg     *config.Config
	log     logger.Logger
}

func NewAuthService(users repository.UserRepository, records repository.RecordRepository, cfg *config.Config, log logger.Logger) *AuthService {
	return &AuthService{users: users, records: records, cfg: cfg, log: log}
}

// PhoneLogin handles phone number one-click login.
func (s *AuthService) PhoneLogin(ctx context.Context, code string, inheritRecordID int) (map[string]interface{}, error) {
	var phoneNumber string
	var err error

	if strings.HasPrefix(code, "MOCK_CODE_") {
		phoneNumber = strings.TrimPrefix(code, "MOCK_CODE_")
		s.log.InfoContext(ctx, "mock login", "phone", phoneNumber)
	} else {
		phoneNumber, err = s.getPhoneNumberFromWeChat(code)
		if err != nil {
			return nil, fmt.Errorf("failed to get phone number: %w", err)
		}
	}

	u, err := s.getOrCreateUser(ctx, phoneNumber)
	if err != nil {
		return nil, err
	}

	if inheritRecordID > 0 {
		s.log.InfoContext(ctx, "inheriting record to user", "record_id", inheritRecordID, "phone", u.Phone)
		err := s.records.UpdateOneID(ctx, inheritRecordID).SetUser(u).Exec(ctx)
		if err != nil {
			s.log.WarnContext(ctx, "record inheritance failed", "record_id", inheritRecordID, "error", err)
		}
	}

	token, err := s.generateToken(u.Openid)
	if err != nil {
		return nil, err
	}

	return map[string]interface{}{
		"token": token,
		"user":  u,
	}, nil
}

// getPhoneNumberFromWeChat calls WeChat API to get phone number.
func (s *AuthService) getPhoneNumberFromWeChat(code string) (string, error) {
	accessToken, err := s.getAccessToken()
	if err != nil {
		return "", err
	}

	url := fmt.Sprintf("https://api.weixin.qq.com/wxa/business/getuserphonenumber?access_token=%s", accessToken)
	reqBody := map[string]string{"code": code}
	jsonData, err := json.Marshal(reqBody)
	if err != nil {
		return "", fmt.Errorf("failed to encode request: %w", err)
	}

	resp, err := http.Post(url, "application/json", strings.NewReader(string(jsonData)))
	if err != nil {
		return "", fmt.Errorf("failed to call WeChat API: %w", err)
	}
	defer resp.Body.Close()

	var result struct {
		ErrCode   int    `json:"errcode"`
		ErrMsg    string `json:"errmsg"`
		PhoneInfo struct {
			PurePhoneNumber string `json:"purePhoneNumber"`
		} `json:"phone_info"`
	}

	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		return "", fmt.Errorf("failed to decode response: %w", err)
	}
	if result.ErrCode != 0 {
		return "", fmt.Errorf("WeChat returned error: %s", result.ErrMsg)
	}
	return result.PhoneInfo.PurePhoneNumber, nil
}

func (s *AuthService) getAccessToken() (string, error) {
	if s.cfg.WeChatAppID == "" || s.cfg.WeChatAppSecret == "" {
		return "", fmt.Errorf("WECHAT_APPID and WECHAT_APPSECRET must be configured")
	}

	url := fmt.Sprintf("https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid=%s&secret=%s", s.cfg.WeChatAppID, s.cfg.WeChatAppSecret)
	resp, err := http.Get(url)
	if err != nil {
		return "", fmt.Errorf("failed calling wechat token API: %w", err)
	}
	defer resp.Body.Close()

	var result struct {
		AccessToken string `json:"access_token"`
		ErrCode     int    `json:"errcode"`
		ErrMsg      string `json:"errmsg"`
	}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		return "", fmt.Errorf("failed decoding wechat token response: %w", err)
	}
	if result.ErrCode != 0 {
		return "", fmt.Errorf("failed to get access_token: %s", result.ErrMsg)
	}
	return result.AccessToken, nil
}

func (s *AuthService) getOrCreateUser(ctx context.Context, phoneNumber string) (*ent.User, error) {
	u, err := s.users.GetByPhone(ctx, phoneNumber)
	if err == nil {
		s.log.InfoContext(ctx, "found existing user", "user_id", u.ID, "phone", u.Phone)
		return u, nil
	}

	if !ent.IsNotFound(err) {
		return nil, fmt.Errorf("failed querying user by phone: %w", err)
	}

	mockOpenID := fmt.Sprintf("OPENID_%s", phoneNumber)
	u, err = s.users.Create(ctx, mockOpenID, phoneNumber, "phone user", "https://img.js.design/assets/smartFill/img342164da7adb58.jpg")

	if err != nil {
		return nil, fmt.Errorf("failed creating user: %w", err)
	}
	s.log.InfoContext(ctx, "created new user", "user_id", u.ID, "phone", u.Phone)
	return u, nil
}

func (s *AuthService) generateToken(openid string) (string, error) {
	if s.cfg.JWTSecret == "" {
		return "", fmt.Errorf("JWT_SECRET not configured")
	}

	claims := jwt.RegisteredClaims{
		Subject:   openid,
		ExpiresAt: jwt.NewNumericDate(time.Now().Add(720 * time.Hour)),
		IssuedAt:  jwt.NewNumericDate(time.Now()),
	}
	token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
	return token.SignedString([]byte(s.cfg.JWTSecret))
}

// GetProfile returns user profile with live statistics.
func (s *AuthService) GetProfile(ctx context.Context, openid string) (map[string]interface{}, error) {
	u, err := s.users.GetByOpenID(ctx, openid)
	if err != nil {
		return nil, err
	}

	// 1. Count records (memoir chapters)
	recordCount, err := s.records.CountByOpenID(ctx, openid)
	if err != nil {
		recordCount = 0
	}

	// 2. Calculate member days
	memberDays := int(time.Since(u.CreatedAt).Hours()/24) + 1

	// Return rich data structure, compatible with frontend
	return map[string]interface{}{
		"id":           u.ID,
		"openid":       u.Openid,
		"nickname":     u.Nickname,
		"avatar_url":   u.AvatarURL,
		"phone":        u.Phone,
		"xp":           u.Xp,
		"level":        u.Level,
		"created_at":   u.CreatedAt,
		"record_count": recordCount, // live record count
		"member_days":  memberDays,  // active days
	}, nil
}

func (s *AuthService) UpdateProfile(ctx context.Context, openid, nickname, avatarURL string) (*ent.User, error) {
	u, err := s.users.GetByOpenID(ctx, openid)
	if err != nil {
		return nil, err
	}
	return u.Update().SetNickname(nickname).SetAvatarURL(avatarURL).Save(ctx)
}
