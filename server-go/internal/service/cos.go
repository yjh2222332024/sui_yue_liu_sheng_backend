package service

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"time"
	"xiangyinben-go/internal/config"

	"github.com/tencentyun/cos-go-sdk-v5"
)

type COSService struct {
	client *cos.Client
	bucket string
	region string
	secretID string
	secretKey string
}

func NewCOSService(cfg *config.Config) *COSService {
	u, _ := url.Parse(fmt.Sprintf("https://%s.cos.%s.myqcloud.com", cfg.COSBucket, cfg.COSRegion))
	b := &cos.BaseURL{BucketURL: u}
	client := cos.NewClient(b, &http.Client{
		Transport: &cos.AuthorizationTransport{
			SecretID:  cfg.COSSecretID,
			SecretKey: cfg.COSSecretKey,
		},
	})

	return &COSService{
		client: client,
		bucket: cfg.COSBucket,
		region: cfg.COSRegion,
		secretID: cfg.COSSecretID,
		secretKey: cfg.COSSecretKey,
	}
}

// GetPresignedURL generates a pre-signed upload URL.
func (s *COSService) GetPresignedURL(ctx context.Context, filename, method string) (map[string]string, error) {
	key := fmt.Sprintf("uploads/%d_%s", time.Now().Unix(), filename)

	if method == "" {
		method = http.MethodPut
	}

	presignedURL, err := s.client.Object.GetPresignedURL(ctx, method, key, s.secretID, s.secretKey, time.Minute*30, nil)
	if err != nil {
		return nil, err
	}

	finalURL := fmt.Sprintf("https://%s.cos.%s.myqcloud.com/%s", s.bucket, s.region, key)

	return map[string]string{
		"upload_url": presignedURL.String(),
		"final_url":  finalURL,
		"key":        key,
	}, nil
}

// UploadFromURL downloads from a URL and streams to COS.
func (s *COSService) UploadFromURL(ctx context.Context, targetURL, folder string) (string, error) {
	resp, err := http.Get(targetURL)
	if err != nil {
		return "", fmt.Errorf("failed to fetch URL: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return "", fmt.Errorf("failed to fetch URL, status: %d", resp.StatusCode)
	}

	ext := ".mp4"
	if targetURL != "" {
		if targetURL[len(targetURL)-4:] == ".jpg" || targetURL[len(targetURL)-4:] == ".png" {
			ext = targetURL[len(targetURL)-4:]
		} else if targetURL[len(targetURL)-5:] == ".jpeg" {
			ext = ".jpeg"
		}
	}
	key := fmt.Sprintf("%s/%d%s", folder, time.Now().UnixNano(), ext)

	_, err = s.client.Object.Put(ctx, key, resp.Body, nil)
	if err != nil {
		return "", fmt.Errorf("failed to upload to COS: %w", err)
	}

	finalURL := fmt.Sprintf("https://%s.cos.%s.myqcloud.com/%s", s.bucket, s.region, key)
	return finalURL, nil
}

// MergeAudioVideo merges audio into video using ffmpeg, returns the new video URL.
func (s *COSService) MergeAudioVideo(ctx context.Context, videoURL, audioURL, folder string) (string, error) {
	tmpDir, err := os.MkdirTemp("", "merge_*")
	if err != nil {
		return "", fmt.Errorf("failed to create temp dir: %w", err)
	}
	defer os.RemoveAll(tmpDir)

	videoPath := filepath.Join(tmpDir, "video.mp4")
	audioPath := filepath.Join(tmpDir, "audio.mp3")
	outputPath := filepath.Join(tmpDir, "output.mp4")

	if err := downloadFile(videoURL, videoPath); err != nil {
		return "", fmt.Errorf("failed to download video: %w", err)
	}
	if err := downloadFile(audioURL, audioPath); err != nil {
		return "", fmt.Errorf("failed to download audio: %w", err)
	}

	cmd := exec.CommandContext(ctx, "ffmpeg", "-y",
		"-i", videoPath,
		"-i", audioPath,
		"-c:v", "copy",
		"-c:a", "aac",
		"-map", "0:v:0",
		"-map", "1:a:0",
		"-shortest",
		outputPath,
	)
	cmd.Stdout = nil
	cmd.Stderr = nil

	if err := cmd.Run(); err != nil {
		return "", fmt.Errorf("ffmpeg merge failed: %w", err)
	}

	outFile, err := os.Open(outputPath)
	if err != nil {
		return "", fmt.Errorf("failed to open merged video: %w", err)
	}
	defer outFile.Close()

	key := fmt.Sprintf("%s/%d.mp4", folder, time.Now().UnixNano())
	_, err = s.client.Object.Put(ctx, key, outFile, nil)
	if err != nil {
		return "", fmt.Errorf("failed to upload merged video to COS: %w", err)
	}

	finalURL := fmt.Sprintf("https://%s.cos.%s.myqcloud.com/%s", s.bucket, s.region, key)
	return finalURL, nil
}

func downloadFile(url, dest string) error {
	resp, err := http.Get(url)
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("download failed with status: %d", resp.StatusCode)
	}

	out, err := os.Create(dest)
	if err != nil {
		return err
	}
	defer out.Close()

	_, err = io.Copy(out, resp.Body)
	return err
}
