from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from openai import OpenAI
import time

app = Flask(__name__)
CORS(app)

# Initialize OpenAI client
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def get_simple_explanation(text):
    """
    Gets a simple explanation suitable for students using GPT-4o.
    
    Args:
        text (str): The text to explain
        
    Returns:
        dict: Contains 'explanation' and 'type' (word/sentence/paragraph)
    """
    try:
        # Determine text type
        word_count = len(text.split())
        if word_count == 1:
            text_type = "word"
            prompt = f"Define the word '{text}' in very simple terms that a blind student can understand. Keep it to 1-2 short sentences. Use everyday language. Only provide the definition, no extra text."
        elif word_count <= 20:
            text_type = "sentence"
            prompt = f"Explain this sentence in very simple terms that a blind student can understand: '{text}'. Keep it brief, clear, and concise. Only provide the explanation, no extra text."
        else:
            text_type = "paragraph"
            prompt = f"Summarize and explain this text in very simple terms that a blind student can understand: '{text}'. Keep it concise and clear. Only provide the explanation, no extra text."
        
        # Call GPT-4o API
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that explains words and sentences in simple, clear language for blind students. Always provide concise, easy-to-understand explanations without any formatting, markdown, or special characters."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=200,
            temperature=0.7
        )
        
        # Extract text response
        explanation = response.choices[0].message.content.strip()
        
        return {
            "explanation": explanation,
            "text_type": text_type,
            "word_count": word_count
        }
        
    except Exception as e:
        raise Exception(f"OpenAI API Error: {str(e)}")

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "Braille Explanation API",
        "timestamp": time.time()
    }), 200

@app.route('/explain', methods=['POST'])
def explain_text():
    """
    Main endpoint to get explanation of text.
    Expects JSON: {"text": "word or sentence to explain"}
    Returns JSON: {"explanation": "simple explanation", "status": 200}
    """
    start_time = time.time()
    
    try:
        # Validate request
        if not request.is_json:
            return jsonify({
                "error": "Request must be JSON",
                "explanation": "Invalid request format. Please send JSON data.",
                "status": 400
            }), 400
        
        data = request.get_json()
        
        # Check if text field exists
        if 'text' not in data:
            return jsonify({
                "error": "Missing 'text' field",
                "explanation": "No text provided. Please include text in your request.",
                "status": 400
            }), 400
        
        selected_text = data['text'].strip()
        
        # Validate text is not empty
        if not selected_text:
            return jsonify({
                "error": "Empty text",
                "explanation": "Text cannot be empty. Please provide valid text.",
                "status": 400
            }), 400
        
        # Check text length (max 1000 characters)
        if len(selected_text) > 1000:
            return jsonify({
                "error": "Text too long",
                "explanation": "Text is too long. Please provide text under 1000 characters.",
                "status": 400
            }), 400
        
        # Get explanation
        result = get_simple_explanation(selected_text)
        
        # Calculate response time
        response_time = round((time.time() - start_time) * 1000, 2)
        
        # Return successful response
        return jsonify({
            "explanation": result["explanation"],
            "text_type": result["text_type"],
            "word_count": result["word_count"],
            "response_time_ms": response_time,
            "status": 200
        }), 200
        
    except Exception as e:
        # Log error (in production, use proper logging)
        print(f"Error in /explain endpoint: {str(e)}")
        
        # Return error response
        return jsonify({
            "error": "Processing error",
            "explanation": "Unable to get explanation. Please try again later.",
            "status": 500
        }), 500

@app.route('/', methods=['GET'])
def root():
    """Root endpoint with API information"""
    return jsonify({
        "service": "Braille Explanation API",
        "version": "1.0",
        "model": "GPT-4o",
        "endpoints": {
            "POST /explain": "Get explanation of text",
            "GET /health": "Health check"
        },
        "usage": {
            "method": "POST",
            "url": "/explain",
            "body": {"text": "your word or sentence here"},
            "response": {"explanation": "simple explanation", "status": 200}
        }
    }), 200

@app.errorhandler(404)
def not_found(e):
    return jsonify({
        "error": "Endpoint not found",
        "explanation": "The requested endpoint does not exist.",
        "status": 404
    }), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({
        "error": "Internal server error",
        "explanation": "An unexpected error occurred. Please try again.",
        "status": 500
    }), 500

if __name__ == '__main__':
    # Check if API key is set
    if not os.environ.get("OPENAI_API_KEY"):
        print("WARNING: OPENAI_API_KEY environment variable not set!")
        print("Please set it before running the server.")
    
    # Run server
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)