from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv
from PIL import Image
import io
import logging
import onnxruntime as ort
import numpy as np

load_dotenv()

app = FastAPI(title="HealthNest ML Service")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load ONNX Model
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "model.onnx")
onnx_session = None

try:
    if os.path.exists(MODEL_PATH):
        onnx_session = ort.InferenceSession(MODEL_PATH)
        logger.info(f"ONNX model loaded successfully from {MODEL_PATH}")
        
        # Log model input/output info
        input_name = onnx_session.get_inputs()[0].name
        input_shape = onnx_session.get_inputs()[0].shape
        logger.info(f"Model input: {input_name}, shape: {input_shape}")
    else:
        logger.warning(f"ONNX model not found at {MODEL_PATH}")
except Exception as e:
    logger.error(f"Error loading ONNX model: {str(e)}")

def preprocess_image(image: Image.Image, target_size=(224, 224)):
    """
    Preprocess image for model inference
    """
    try:
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Resize image
        image = image.resize(target_size)
        
        # Convert to numpy array and normalize
        img_array = np.array(image).astype(np.float32)
        
        # Normalize to [0, 1]
        img_array = img_array / 255.0
        
        # Transpose to CHW format (channels, height, width)
        img_array = np.transpose(img_array, (2, 0, 1))
        
        # Add batch dimension
        img_array = np.expand_dims(img_array, axis=0)
        
        return img_array
    except Exception as e:
        logger.error(f"Error preprocessing image: {str(e)}")
        raise

def run_inference(image_array):
    """
    Run inference on preprocessed image
    """
    if onnx_session is None:
        raise HTTPException(status_code=500, detail="ML model not loaded")
    
    try:
        input_name = onnx_session.get_inputs()[0].name
        outputs = onnx_session.run(None, {input_name: image_array})
        return outputs[0]
    except Exception as e:
        logger.error(f"Error during inference: {str(e)}")
        raise

@app.get("/")
async def root():
    return {"message": "HealthNest ML Service", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/api/ml/analyze-image")
async def analyze_medical_image(file: UploadFile = File(...)):
    """
    Analyze medical images using ONNX ML model.
    """
    try:
        # Read the uploaded file
        contents = await file.read()
        
        # Validate it's an image
        try:
            image = Image.open(io.BytesIO(contents))
            width, height = image.size
            format_type = image.format
        except Exception as e:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Run ML model inference if model is loaded
        analysis_result = {
            "document_type": "Medical Scan",
            "image_info": {
                "width": width,
                "height": height,
                "format": format_type
            },
            "findings": [],
            "confidence": 0.0,
            "recommendations": []
        }
        
        if onnx_session is not None:
            try:
                # Preprocess image
                img_array = preprocess_image(image)
                
                # Run inference
                predictions = run_inference(img_array)
                
                # Process predictions
                # Note: This is a generic implementation. Adjust based on your model's output format
                max_confidence = float(np.max(predictions))
                predicted_class = int(np.argmax(predictions))
                
                # Map class indices to medical conditions (adjust based on your model)
                class_labels = {
                    0: "Normal - No abnormalities detected",
                    1: "Abnormality detected - Further examination recommended",
                    2: "Potential pathology - Consult specialist",
                    # Add more classes based on your model
                }
                
                analysis_result.update({
                    "findings": [
                        class_labels.get(predicted_class, f"Class {predicted_class} detected"),
                        f"Analysis complete with {max_confidence*100:.2f}% confidence"
                    ],
                    "confidence": max_confidence,
                    "predicted_class": predicted_class,
                    "recommendations": [
                        "This is AI-assisted analysis, not a medical diagnosis",
                        "Always consult qualified healthcare professionals",
                        "Use this analysis as supplementary information only"
                    ]
                })
                
                logger.info(f"Analyzed image: {file.filename}, prediction: class {predicted_class}, confidence: {max_confidence:.4f}")
                
            except Exception as e:
                logger.error(f"ML inference error: {str(e)}")
                analysis_result["findings"].append("ML analysis unavailable, basic image processing completed")
                analysis_result["recommendations"].append(f"ML Error: {str(e)}")
        else:
            analysis_result["findings"] = [
                "Image successfully received and validated",
                "ML model not available - using basic analysis"
            ]
            analysis_result["recommendations"] = [
                "ML model integration pending",
                "Consult with healthcare professionals for medical interpretation"
            ]
        
        return analysis_result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing image: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ml/analyze-report")
async def analyze_medical_report(file: UploadFile = File(...)):
    """
    Analyze medical reports (PDF/documents) using ML model.
    This is a placeholder for your pre-trained ML model.
    """
    try:
        contents = await file.read()
        file_size = len(contents)
        
        # TODO: Replace this with your actual ML model prediction
        analysis = {
            "document_type": "Medical Report",
            "file_info": {
                "filename": file.filename,
                "size_bytes": file_size,
                "content_type": file.content_type
            },
            "findings": [
                "Document successfully received",
                "Awaiting ML model integration for detailed analysis"
            ],
            "key_metrics": {},
            "recommendations": [
                "Please integrate your pre-trained ML model for accurate analysis",
                "Consult with healthcare professionals for medical interpretation"
            ]
        }
        
        logger.info(f"Analyzed report: {file.filename}, size: {file_size} bytes")
        
        return analysis
        
    except Exception as e:
        logger.error(f"Error analyzing report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)