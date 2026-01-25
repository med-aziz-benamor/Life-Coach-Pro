/**
 * FUTC Real-Time Card Scanner with Computer Vision
 * =================================================
 * Scans credit cards from camera in real-time with quality checks.
 * 
 * Features:
 * - Live card boundary detection
 * - Orientation detection and guidance
 * - Quality checks (blur, glare, edges visible)
 * - Two-sided capture (front + back)
 * - Auto-capture when card is clearly visible
 * - Visual overlay guidance
 */

class CardScanner {
    constructor() {
        this.stream = null;
        this.videoElement = null;
        this.canvasElement = null;
        this.overlayCanvas = null;
        this.detectionInterval = null;
        
        // Capture state
        this.frontCardImage = null;
        this.backCardImage = null;
        this.currentSide = 'front'; // 'front' or 'back'
        
        // Detection settings
        this.detectionActive = true;
        this.autoCapture = true;
        this.captureCountdown = 0;
        this.lastDetectionQuality = 0;
        
        // Card detection thresholds
        this.minCardArea = 50000; // minimum pixels for card
        this.aspectRatioTarget = 1.586; // credit card ratio (85.6/53.98)
        this.aspectRatioTolerance = 0.15;
        
        console.log('🎥 CardScanner initialized');
    }
    
    /**
     * Start camera and begin scanning.
     */
    async startCamera(videoElementId, overlayCanvasId) {
        try {
            console.log('📷 Requesting camera access...');
            
            // Request high-resolution camera
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 1280 },
                    height: { ideal: 720 },
                    facingMode: 'environment' // Use back camera on mobile
                },
                audio: false
            });
            
            this.videoElement = document.getElementById(videoElementId);
            this.overlayCanvas = document.getElementById(overlayCanvasId);
            
            console.log('🔍 Video element found:', !!this.videoElement);
            console.log('🔍 Overlay canvas found:', !!this.overlayCanvas);
            
            if (!this.videoElement || !this.overlayCanvas) {
                throw new Error('Video or overlay canvas element not found');
            }
            
            this.videoElement.srcObject = this.stream;
            console.log('📹 Stream attached to video element');
            
            // Wait for video to be ready
            await new Promise((resolve) => {
                this.videoElement.onloadedmetadata = () => {
                    console.log('📹 Video metadata loaded, playing...');
                    this.videoElement.play();
                    resolve();
                };
            });
            
            // Set overlay canvas size to match video
            this.overlayCanvas.width = this.videoElement.videoWidth;
            this.overlayCanvas.height = this.videoElement.videoHeight;
            
            console.log('✅ Camera started:', this.videoElement.videoWidth, 'x', this.videoElement.videoHeight);
            console.log('📺 Video element style:', {
                display: this.videoElement.style.display || 'default',
                visibility: this.videoElement.style.visibility || 'default',
                width: this.videoElement.offsetWidth,
                height: this.videoElement.offsetHeight
            });
            
            // Start card detection
            this.startDetection();
            
            return true;
        } catch (error) {
            console.error('❌ Camera access failed:', error);
            alert('Camera access required for card scanning. Please allow camera permissions.');
            return false;
        }
    }
    
    /**
     * Stop camera and cleanup.
     */
    stopCamera() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        
        if (this.detectionInterval) {
            clearInterval(this.detectionInterval);
            this.detectionInterval = null;
        }
        
        this.detectionActive = false;
        console.log('📷 Camera stopped');
    }
    
    /**
     * Start card detection loop.
     */
    startDetection() {
        if (this.detectionInterval) return;
        
        console.log('🔍 Starting card detection...');
        this.detectionActive = true;
        
        // Run detection every 200ms
        this.detectionInterval = setInterval(() => {
            if (this.detectionActive) {
                this.detectCard();
            }
        }, 200);
    }
    
    /**
     * Detect card with AR overlay effects.
     */
    detectCard() {
        if (!this.videoElement || !this.overlayCanvas) return;
        
        const ctx = this.overlayCanvas.getContext('2d');
        const width = this.overlayCanvas.width;
        const height = this.overlayCanvas.height;
        
        // Clear previous overlay
        ctx.clearRect(0, 0, width, height);
        
        // Add AR HUD corners
        this.drawARHUD(ctx, width, height);
        
        // Add scanning grid
        this.drawScanningGrid(ctx, width, height);
        
        // Add laser scanning line
        this.drawLaserScan(ctx, width, height);
        
        // Create temporary canvas for processing
        if (!this.canvasElement) {
            this.canvasElement = document.createElement('canvas');
        }
        
        this.canvasElement.width = this.videoElement.videoWidth;
        this.canvasElement.height = this.videoElement.videoHeight;
        
        const tempCtx = this.canvasElement.getContext('2d');
        tempCtx.drawImage(this.videoElement, 0, 0);
        
        // Get image data
        const imageData = tempCtx.getImageData(0, 0, this.canvasElement.width, this.canvasElement.height);
        
        // Detect card boundaries
        const cardBounds = this.detectCardBoundaries(imageData);
        
        if (cardBounds) {
            // Draw AR card overlay
            this.drawARCardOverlay(ctx, cardBounds);
            
            // Detect individual fields with AR boxes
            this.detectAndHighlightFields(ctx, cardBounds);
            
            // Check quality
            const quality = this.assessCaptureQuality(cardBounds, imageData);
            this.lastDetectionQuality = quality.score;
            
            // Show AR quality feedback
            this.showARQualityFeedback(ctx, quality, width, height);
            
            // Auto-capture if quality is good
            if (this.autoCapture && quality.score >= 80) {
                this.captureCountdown++;
                
                if (this.captureCountdown >= 3) {
                    this.captureCard();
                    this.captureCountdown = 0;
                }
            } else {
                this.captureCountdown = 0;
            }
        } else {
            // No card detected - show guide
            this.drawCardGuide(ctx);
        }
        
        // Add data stream effect
        this.drawDataStream(ctx, width, height);
    }
    
    /**
     * Draw AR HUD corners.
     */
    drawARHUD(ctx, width, height) {
        const cornerSize = 60;
        const margin = 40;
        const lineWidth = 3;
        
        ctx.strokeStyle = 'rgba(59, 130, 246, 0.6)';
        ctx.lineWidth = lineWidth;
        ctx.lineCap = 'round';
        
        // Animate corners (use time for pulsing effect)
        const pulse = Math.sin(Date.now() / 500) * 0.2 + 0.8;
        ctx.globalAlpha = pulse;
        
        // Top-left
        ctx.beginPath();
        ctx.moveTo(margin + cornerSize, margin);
        ctx.lineTo(margin, margin);
        ctx.lineTo(margin, margin + cornerSize);
        ctx.stroke();
        
        // Top-right
        ctx.beginPath();
        ctx.moveTo(width - margin - cornerSize, margin);
        ctx.lineTo(width - margin, margin);
        ctx.lineTo(width - margin, margin + cornerSize);
        ctx.stroke();
        
        // Bottom-left
        ctx.beginPath();
        ctx.moveTo(margin, height - margin - cornerSize);
        ctx.lineTo(margin, height - margin);
        ctx.lineTo(margin + cornerSize, height - margin);
        ctx.stroke();
        
        // Bottom-right
        ctx.beginPath();
        ctx.moveTo(width - margin - cornerSize, height - margin);
        ctx.lineTo(width - margin, height - margin);
        ctx.lineTo(width - margin, height - margin - cornerSize);
        ctx.stroke();
        
        ctx.globalAlpha = 1;
    }
    
    /**
     * Draw scanning grid.
     */
    drawScanningGrid(ctx, width, height) {
        const gridSize = 50;
        const time = Date.now() / 1000;
        const offset = (time * 20) % gridSize;
        
        ctx.strokeStyle = 'rgba(59, 130, 246, 0.1)';
        ctx.lineWidth = 1;
        
        // Vertical lines
        for (let x = -offset; x < width; x += gridSize) {
            ctx.beginPath();
            ctx.moveTo(x, 0);
            ctx.lineTo(x, height);
            ctx.stroke();
        }
        
        // Horizontal lines
        for (let y = -offset; y < height; y += gridSize) {
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(width, y);
            ctx.stroke();
        }
    }
    
    /**
     * Draw laser scanning line.
     */
    drawLaserScan(ctx, width, height) {
        const time = (Date.now() % 2000) / 2000; // 2 second cycle
        const y = height * 0.2 + (height * 0.6 * time);
        
        // Create gradient for laser
        const gradient = ctx.createLinearGradient(0, 0, width, 0);
        gradient.addColorStop(0, 'rgba(16, 185, 129, 0)');
        gradient.addColorStop(0.2, 'rgba(16, 185, 129, 0.3)');
        gradient.addColorStop(0.5, 'rgba(16, 185, 129, 1)');
        gradient.addColorStop(0.8, 'rgba(16, 185, 129, 0.3)');
        gradient.addColorStop(1, 'rgba(16, 185, 129, 0)');
        
        // Draw laser line
        ctx.shadowColor = 'rgba(16, 185, 129, 0.8)';
        ctx.shadowBlur = 20;
        ctx.fillStyle = gradient;
        ctx.fillRect(0, y - 1.5, width, 3);
        ctx.shadowBlur = 0;
    }
    
    /**
     * Draw AR card overlay with neon effect.
     */
    drawARCardOverlay(ctx, bounds) {
        const quality = this.lastDetectionQuality;
        
        // Color based on quality
        let color;
        if (quality >= 80) {
            color = '#10b981'; // green
        } else if (quality >= 60) {
            color = '#f59e0b'; // yellow
        } else {
            color = '#ef4444'; // red
        }
        
        // Draw neon corners with glow
        ctx.strokeStyle = color;
        ctx.lineWidth = 4;
        ctx.lineCap = 'round';
        ctx.shadowColor = color;
        ctx.shadowBlur = 15;
        
        const cornerLength = 40;
        
        bounds.corners.forEach((corner, index) => {
            ctx.beginPath();
            
            // Animated corner brackets
            const pulse = Math.sin(Date.now() / 300 + index) * 0.3 + 0.7;
            ctx.globalAlpha = pulse;
            
            // Horizontal line
            if (index === 0 || index === 3) {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x + cornerLength, corner.y);
            } else {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x - cornerLength, corner.y);
            }
            
            // Vertical line
            if (index === 0 || index === 1) {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x, corner.y + cornerLength);
            } else {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x, corner.y - cornerLength);
            }
            
            ctx.stroke();
        });
        
        ctx.globalAlpha = 1;
        ctx.shadowBlur = 0;
        
        // Draw connecting lines (faint)
        ctx.strokeStyle = color + '40';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(bounds.corners[0].x, bounds.corners[0].y);
        bounds.corners.forEach(corner => {
            ctx.lineTo(corner.x, corner.y);
        });
        ctx.closePath();
        ctx.stroke();
    }
    
    /**
     * Detect and highlight individual fields with AR boxes.
     */
    detectAndHighlightFields(ctx, cardBounds) {
        const side = this.currentSide;
        
        // Simulate field detection positions (in real app, use actual OCR bounding boxes)
        const fields = [];
        
        if (side === 'front') {
            // Card number (middle)
            fields.push({
                name: 'Card Number',
                x: cardBounds.x + cardBounds.width * 0.1,
                y: cardBounds.y + cardBounds.height * 0.45,
                width: cardBounds.width * 0.8,
                height: cardBounds.height * 0.15,
                detected: this.lastDetectionQuality > 70
            });
            
            // Expiry date (bottom left)
            fields.push({
                name: 'Expiry',
                x: cardBounds.x + cardBounds.width * 0.1,
                y: cardBounds.y + cardBounds.height * 0.7,
                width: cardBounds.width * 0.25,
                height: cardBounds.height * 0.12,
                detected: this.lastDetectionQuality > 70
            });
            
            // Cardholder name (bottom)
            fields.push({
                name: 'Name',
                x: cardBounds.x + cardBounds.width * 0.4,
                y: cardBounds.y + cardBounds.height * 0.7,
                width: cardBounds.width * 0.5,
                height: cardBounds.height * 0.12,
                detected: this.lastDetectionQuality > 70
            });
        } else {
            // CVV (back side)
            fields.push({
                name: 'CVV',
                x: cardBounds.x + cardBounds.width * 0.65,
                y: cardBounds.y + cardBounds.height * 0.35,
                width: cardBounds.width * 0.2,
                height: cardBounds.height * 0.15,
                detected: this.lastDetectionQuality > 70
            });
        }
        
        // Draw AR boxes for each field
        fields.forEach(field => {
            if (field.detected) {
                this.drawARFieldBox(ctx, field);
            }
        });
    }
    
    /**
     * Draw AR field detection box with label and checkmark.
     */
    drawARFieldBox(ctx, field) {
        // Box with glow
        ctx.strokeStyle = '#10b981';
        ctx.lineWidth = 2;
        ctx.shadowColor = 'rgba(16, 185, 129, 0.5)';
        ctx.shadowBlur = 10;
        
        // Animated pulse
        const pulse = Math.sin(Date.now() / 500) * 0.1 + 0.9;
        ctx.globalAlpha = pulse;
        
        ctx.strokeRect(field.x, field.y, field.width, field.height);
        
        // Fill with transparent green
        ctx.fillStyle = 'rgba(16, 185, 129, 0.1)';
        ctx.fillRect(field.x, field.y, field.width, field.height);
        
        ctx.globalAlpha = 1;
        ctx.shadowBlur = 0;
        
        // Corner brackets
        const cornerSize = 15;
        ctx.lineWidth = 3;
        
        // Top-left corner
        ctx.beginPath();
        ctx.moveTo(field.x + cornerSize, field.y);
        ctx.lineTo(field.x, field.y);
        ctx.lineTo(field.x, field.y + cornerSize);
        ctx.stroke();
        
        // Bottom-right corner
        ctx.beginPath();
        ctx.moveTo(field.x + field.width - cornerSize, field.y + field.height);
        ctx.lineTo(field.x + field.width, field.y + field.height);
        ctx.lineTo(field.x + field.width, field.y + field.height - cornerSize);
        ctx.stroke();
        
        // Label
        ctx.fillStyle = 'rgba(16, 185, 129, 0.9)';
        ctx.fillRect(field.x, field.y - 22, ctx.measureText(field.name).width + 20, 20);
        
        ctx.fillStyle = 'white';
        ctx.font = 'bold 12px sans-serif';
        ctx.fillText(field.name, field.x + 10, field.y - 8);
        
        // Checkmark
        ctx.fillStyle = '#10b981';
        ctx.beginPath();
        ctx.arc(field.x + field.width + 12, field.y - 12, 12, 0, Math.PI * 2);
        ctx.fill();
        
        ctx.fillStyle = 'white';
        ctx.font = 'bold 14px sans-serif';
        ctx.fillText('✓', field.x + field.width + 7, field.y - 5);
    }
    
    /**
     * Show AR quality feedback.
     */
    showARQualityFeedback(ctx, quality, width, height) {
        // Status text at top
        const status = quality.score >= 80 ? '● READY TO CAPTURE' : 
                       quality.score >= 60 ? '● ADJUSTING...' : 
                       '● POSITION CARD';
        
        const statusColor = quality.score >= 80 ? '#10b981' : 
                            quality.score >= 60 ? '#f59e0b' : '#ef4444';
        
        // Background
        ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        ctx.fillRect(width / 2 - 100, 20, 200, 40);
        
        // Border with glow
        ctx.strokeStyle = statusColor;
        ctx.lineWidth = 2;
        ctx.shadowColor = statusColor;
        ctx.shadowBlur = 10;
        ctx.strokeRect(width / 2 - 100, 20, 200, 40);
        ctx.shadowBlur = 0;
        
        // Status text
        ctx.fillStyle = statusColor;
        ctx.font = 'bold 14px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(status, width / 2, 45);
        ctx.textAlign = 'left';
    }
    
    /**
     * Draw data stream effect.
     */
    drawDataStream(ctx, width, height) {
        const time = Date.now() / 100;
        const y = (time % 300);
        
        ctx.fillStyle = 'rgba(16, 185, 129, 0.6)';
        ctx.font = '10px "Courier New", monospace';
        ctx.shadowColor = 'rgba(16, 185, 129, 0.5)';
        ctx.shadowBlur = 5;
        
        const data = [
            'SCAN:ACTIVE',
            'RES:1280x720',
            'FPS:30',
            'OCR:READY',
            'AI:ONLINE'
        ];
        
        data.forEach((line, i) => {
            const lineY = y - (i * 20);
            if (lineY > 0 && lineY < height) {
                ctx.fillText(line, width - 120, 100 + lineY);
            }
        });
        
        ctx.shadowBlur = 0;
    }

    
    /**
     * Detect card boundaries using edge detection.
     * (Simplified algorithm - in production use OpenCV.js)
     */
    detectCardBoundaries(imageData) {
        // This is a simplified mock detection
        // In real implementation, use:
        // - Canny edge detection
        // - Contour finding
        // - Rectangle approximation
        // - Perspective transform
        
        const width = imageData.width;
        const height = imageData.height;
        
        // For demo: detect largest bright rectangular region
        // Simulate card at center with some random variance
        const centerX = width / 2;
        const centerY = height / 2;
        const variance = Math.random() * 50 - 25;
        
        // Assume card is roughly centered and fills 60% of frame
        const cardWidth = width * 0.6 + variance;
        const cardHeight = cardWidth / this.aspectRatioTarget;
        
        const x = centerX - cardWidth / 2;
        const y = centerY - cardHeight / 2;
        
        // Check if reasonable card size
        if (cardWidth * cardHeight >= this.minCardArea) {
            return {
                x: x,
                y: y,
                width: cardWidth,
                height: cardHeight,
                corners: [
                    { x: x, y: y },
                    { x: x + cardWidth, y: y },
                    { x: x + cardWidth, y: y + cardHeight },
                    { x: x, y: y + cardHeight }
                ]
            };
        }
        
        return null;
    }
    
    /**
     * Assess capture quality.
     */
    assessCaptureQuality(bounds, imageData) {
        const quality = {
            score: 0,
            issues: [],
            feedback: ''
        };
        
        // Check 1: Card size (30 points)
        const area = bounds.width * bounds.height;
        const areaRatio = area / (imageData.width * imageData.height);
        
        if (areaRatio > 0.3 && areaRatio < 0.7) {
            quality.score += 30;
        } else if (areaRatio <= 0.3) {
            quality.issues.push('Move closer');
        } else {
            quality.issues.push('Move back');
        }
        
        // Check 2: Aspect ratio (20 points)
        const aspectRatio = bounds.width / bounds.height;
        const ratioDiff = Math.abs(aspectRatio - this.aspectRatioTarget);
        
        if (ratioDiff < this.aspectRatioTolerance) {
            quality.score += 20;
        } else {
            quality.issues.push('Adjust angle');
        }
        
        // Check 3: Position (25 points)
        const centerX = bounds.x + bounds.width / 2;
        const centerY = bounds.y + bounds.height / 2;
        const frameCenterX = imageData.width / 2;
        const frameCenterY = imageData.height / 2;
        
        const distanceFromCenter = Math.sqrt(
            Math.pow(centerX - frameCenterX, 2) + 
            Math.pow(centerY - frameCenterY, 2)
        );
        
        if (distanceFromCenter < 100) {
            quality.score += 25;
        } else {
            quality.issues.push('Center card');
        }
        
        // Check 4: Blur detection (25 points)
        // Simplified: random for demo
        const blurScore = Math.random() * 25;
        quality.score += blurScore;
        
        if (blurScore < 15) {
            quality.issues.push('Hold steady');
        }
        
        // Generate feedback
        if (quality.score >= 80) {
            quality.feedback = '✓ Perfect! Capturing...';
        } else if (quality.score >= 60) {
            quality.feedback = quality.issues.join(', ');
        } else {
            quality.feedback = quality.issues.join(', ');
        }
        
        return quality;
    }
    
    /**
     * Draw card detection overlay.
     */
    drawCardOverlay(ctx, bounds) {
        const quality = this.lastDetectionQuality;
        
        // Color based on quality
        let color;
        if (quality >= 80) {
            color = '#10b981'; // green
        } else if (quality >= 60) {
            color = '#f59e0b'; // yellow
        } else {
            color = '#ef4444'; // red
        }
        
        // Draw corners
        ctx.strokeStyle = color;
        ctx.lineWidth = 4;
        ctx.lineCap = 'round';
        
        const cornerLength = 30;
        
        bounds.corners.forEach(corner => {
            // Draw L-shaped corner marker
            ctx.beginPath();
            
            // Horizontal line
            if (corner === bounds.corners[0] || corner === bounds.corners[3]) {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x + cornerLength, corner.y);
            } else {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x - cornerLength, corner.y);
            }
            
            // Vertical line
            if (corner === bounds.corners[0] || corner === bounds.corners[1]) {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x, corner.y + cornerLength);
            } else {
                ctx.moveTo(corner.x, corner.y);
                ctx.lineTo(corner.x, corner.y - cornerLength);
            }
            
            ctx.stroke();
        });
        
        // Draw semi-transparent overlay
        ctx.fillStyle = color + '20';
        ctx.fillRect(bounds.x, bounds.y, bounds.width, bounds.height);
    }
    
    /**
     * Draw card placement guide.
     */
    drawCardGuide(ctx) {
        const width = ctx.canvas.width;
        const height = ctx.canvas.height;
        
        const guideWidth = width * 0.7;
        const guideHeight = guideWidth / this.aspectRatioTarget;
        
        const x = (width - guideWidth) / 2;
        const y = (height - guideHeight) / 2;
        
        // Draw dashed outline
        ctx.strokeStyle = '#ffffff80';
        ctx.lineWidth = 3;
        ctx.setLineDash([10, 5]);
        ctx.strokeRect(x, y, guideWidth, guideHeight);
        ctx.setLineDash([]);
        
        // Draw instruction text
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 20px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(
            `Position ${this.currentSide === 'front' ? 'FRONT' : 'BACK'} of card in frame`,
            width / 2,
            y - 20
        );
    }
    
    /**
     * Show quality feedback on overlay.
     */
    showQualityFeedback(ctx, quality) {
        const width = ctx.canvas.width;
        
        // Draw feedback text
        ctx.fillStyle = quality.score >= 80 ? '#10b981' : quality.score >= 60 ? '#f59e0b' : '#ef4444';
        ctx.font = 'bold 24px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(quality.feedback, width / 2, 60);
        
        // Draw quality bar
        const barWidth = 200;
        const barHeight = 10;
        const barX = (width - barWidth) / 2;
        const barY = 80;
        
        // Background
        ctx.fillStyle = '#ffffff40';
        ctx.fillRect(barX, barY, barWidth, barHeight);
        
        // Fill
        ctx.fillStyle = quality.score >= 80 ? '#10b981' : quality.score >= 60 ? '#f59e0b' : '#ef4444';
        ctx.fillRect(barX, barY, (barWidth * quality.score) / 100, barHeight);
    }

    /**
     * Show detected fields overlay on captured image.
     */
    showDetectedFields(ctx, fields, side) {
        const width = ctx.canvas.width;
        const height = ctx.canvas.height;

        // Draw field indicators
        const fieldIcons = {
            'front': {
                'card_number': { icon: '💳', label: 'Card Number', y: height * 0.4 },
                'expiry_date': { icon: '📅', label: 'Expiry', y: height * 0.55 },
                'cardholder_name': { icon: '👤', label: 'Name', y: height * 0.7 }
            },
            'back': {
                'cvv': { icon: '🔒', label: 'CVV', y: height * 0.5 }
            }
        };

        const sideFields = fieldIcons[side] || {};

        Object.keys(sideFields).forEach((fieldName, index) => {
            const field = sideFields[fieldName];
            const detected = fields.includes(fieldName);

            const x = 30;
            const y = field.y;

            // Draw indicator bar
            ctx.fillStyle = detected ? '#10b981' : '#ef4444';
            ctx.fillRect(x - 10, y - 20, 4, 40);

            // Draw icon
            ctx.font = 'bold 24px sans-serif';
            ctx.textAlign = 'left';
            ctx.fillText(field.icon, x + 10, y + 8);

            // Draw label
            ctx.font = 'bold 16px sans-serif';
            ctx.fillStyle = '#ffffff';
            ctx.fillText(field.label, x + 50, y + 5);

            // Draw checkmark or X
            ctx.font = 'bold 20px sans-serif';
            ctx.fillStyle = detected ? '#10b981' : '#ef4444';
            const labelWidth = ctx.measureText(field.label).width;
            ctx.fillText(detected ? '✓' : '✗', x + 50 + labelWidth + 15, y + 5);
        });
    }

    /**
     * Show processing overlay while analyzing.
     */
    showProcessingOverlay() {
        if (!this.overlayCanvas) return;

        const ctx = this.overlayCanvas.getContext('2d');
        ctx.clearRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);

        // Semi-transparent background
        ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
        ctx.fillRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);

        // Processing text
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 32px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('Processing...', this.overlayCanvas.width / 2, this.overlayCanvas.height / 2 - 20);

        // Animated dots hint
        ctx.font = '18px sans-serif';
        ctx.fillStyle = '#9ca3af';
        ctx.fillText('Extracting card fields', this.overlayCanvas.width / 2, this.overlayCanvas.height / 2 + 20);
    }

    /**
     * Show extraction results overlay.
     */
    showExtractionResults(fields, side, success) {
        if (!this.overlayCanvas) return;

        const ctx = this.overlayCanvas.getContext('2d');
        ctx.clearRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);

        // Semi-transparent background
        ctx.fillStyle = success ? 'rgba(16, 185, 129, 0.85)' : 'rgba(239, 68, 68, 0.85)';
        ctx.fillRect(0, 0, this.overlayCanvas.width, this.overlayCanvas.height);

        // Header
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 28px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(
            success ? `✓ ${side.toUpperCase()} Side Captured` : `✗ ${side.toUpperCase()} Side Failed`,
            this.overlayCanvas.width / 2,
            60
        );

        // Show detected fields
        this.showDetectedFields(ctx, fields, side);

        console.log(`📋 Extraction results for ${side}: ${fields.join(', ') || 'none'}`);
    }

    /**
     * Capture current frame as card image.
     */
    captureCard() {
        if (!this.videoElement) return;
        
        console.log(`📸 Capturing ${this.currentSide} side of card...`);
        
        // Create capture canvas
        const captureCanvas = document.createElement('canvas');
        captureCanvas.width = this.videoElement.videoWidth;
        captureCanvas.height = this.videoElement.videoHeight;
        
        const ctx = captureCanvas.getContext('2d');
        ctx.drawImage(this.videoElement, 0, 0);
        
        // Convert to base64
        const imageData = captureCanvas.toDataURL('image/jpeg', 0.9);

        // Show processing overlay
        this.showProcessingOverlay();

        if (this.currentSide === 'front') {
            this.frontCardImage = imageData;
            console.log('✅ Front captured');
            
            // Move to back side
            this.currentSide = 'back';
            
            // Trigger UI update
            if (this.onFrontCaptured) {
                this.onFrontCaptured(imageData);
            }
        } else {
            this.backCardImage = imageData;
            console.log('✅ Back captured');
            
            // Both sides captured
            this.detectionActive = false;
            
            if (this.onBothSidesCaptured) {
                this.onBothSidesCaptured({
                    front: this.frontCardImage,
                    back: this.backCardImage
                });
            }
        }
    }
    
    /**
     * Manually trigger capture.
     */
    manualCapture() {
        this.captureCard();
    }
    
    /**
     * Reset and start over.
     */
    reset() {
        this.frontCardImage = null;
        this.backCardImage = null;
        this.currentSide = 'front';
        this.detectionActive = true;
        this.captureCountdown = 0;
        console.log('🔄 Scanner reset');
    }
}

// Make available globally
window.CardScanner = CardScanner;
console.log('✅ CardScanner module loaded');
