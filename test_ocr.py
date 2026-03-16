import requests
import sys

def test_ocr():
    # 1x1 pixel image in base64
    b64_img = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    
    print("Sending to OCR.Space...")
    try:
        response = requests.post(
            "https://api.ocr.space/parse/image",
            data={
                "apikey": "helloworld",
                "base64Image": b64_img,
                "language": "eng",
            }
        )
        print("OCR.Space Response:")
        print(response.json())
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    test_ocr()
