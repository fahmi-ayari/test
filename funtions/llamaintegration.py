import requests
import json
from threading import Thread
from queue import Queue

class PentestAIAgent:
    def __init__(self, model="AutoPenModel", temperature=1):
        self.model = model
        self.temperature = temperature
        self.context = []
        self.response_queue = Queue()

    def _stream_response(self, prompt):
        """Background thread for streaming responses"""
        url = "http://localhost:11434/api/generate"
        full_prompt = f"""
        [SYSTEM] You are a penetration testing AI. Prioritize accuracy and security.
        Context: {self.context[-3:] if self.context else "None"}
        [USER] {prompt}
        """
        
        data = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": True,
            "options": {"temperature": self.temperature}
        }

        try:
            with requests.post(url, json=data, stream=True) as response:
                for line in response.iter_lines():
                    if line:
                        chunk = json.loads(line)
                        if 'response' in chunk:
                            self.response_queue.put(chunk['response'])
            self.response_queue.put(None)  # Stream end marker
        except Exception as e:
            self.response_queue.put(f"ERROR: {str(e)}")

    def query(self, prompt, stream=True):
        """Query Llama3 with optional streaming"""
        if stream:
            # Start streaming thread
            Thread(target=self._stream_response, args=(prompt,), daemon=True).start()
            
            # Yield responses in real-time
            while True:
                chunk = self.response_queue.get()
                if chunk is None:  # Stream ended
                    break
                yield chunk
                
            # Store final context
            full_response = "".join(self._collect_stream())
            self.context.append((prompt, full_response))
        else:
            # Standard blocking request
            url = "http://localhost:11434/api/generate"
            data = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": self.temperature}
            }
            response = requests.post(url, json=data).json()
            self.context.append((prompt, response['response']))
            return response['response']

    def _collect_stream(self):
        """Helper to collect streamed chunks"""
        chunks = []
        while not self.response_queue.empty():
            chunk = self.response_queue.get()
            if chunk and not chunk.startswith("ERROR"):
                chunks.append(chunk)
        return chunks

# Usage Example
if __name__ == "__main__":
    agent = PentestAIAgent(model="AutoPent")
