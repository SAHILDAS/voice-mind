"""Exercise the local app in Chromium and write screenshots with synthetic audio."""
import argparse
import base64
import json
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.request import urlopen

from websockets.sync.client import connect

from backend.models import synthesize


def until(check, seconds=30):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = check()
        if value:
            return value
        time.sleep(.15)
    raise TimeoutError("Browser did not reach the expected state.")


class Browser:
    def __init__(self, socket):
        self.socket = socket
        self.sequence = 0

    def call(self, method, **params):
        self.sequence += 1
        self.socket.send(json.dumps({"id": self.sequence, "method": method, "params": params}))
        while True:
            response = json.loads(self.socket.recv(timeout=20))
            if response.get("id") == self.sequence:
                if "error" in response:
                    raise RuntimeError(response["error"])
                return response.get("result", {})

    def evaluate(self, expression):
        response = self.call("Runtime.evaluate", expression=expression,
                             returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in response:
            raise RuntimeError(response["exceptionDetails"])
        return response["result"].get("value")

    def wait_text(self, selector, content):
        until(lambda: self.evaluate(
            f"document.querySelector({json.dumps(selector)})?.textContent.includes({json.dumps(content)})"))

    def screenshot(self, name):
        path = Path("docs/screenshots") / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"]))


def run(browser, base, fixture):
    browser.call("Page.enable")
    browser.call("Emulation.setDeviceMetricsOverride", width=1440, height=1100,
                 deviceScaleFactor=1, mobile=False)
    browser.call("Page.navigate", url=base)
    browser.wait_text("#models", "Piper")
    browser.wait_text("#project-idea-heading", "The idea behind VoiceMind")
    browser.screenshot("dashboard")

    browser.evaluate("location.hash = '#audio'")
    browser.wait_text("#view h1", "Audio & Transcription")
    document = browser.call("DOM.getDocument")["root"]["nodeId"]
    file_input = browser.call("DOM.querySelector", nodeId=document, selector="input[type=file]")["nodeId"]
    browser.call("DOM.setFileInputFiles", nodeId=file_input, files=[str(fixture)])
    browser.evaluate("document.querySelector('#upload button').click()")
    browser.wait_text("#notice", "Audio ready")
    browser.evaluate("document.querySelector('#language').value = 'en'; document.querySelector('#transcribe').click()")
    browser.wait_text("#transcript h2", "Transcript")
    assert browser.evaluate("document.querySelectorAll('.segment').length > 0")
    browser.screenshot("transcription")
    browser.evaluate("""(() => {
      const input = document.querySelector('.segment textarea');
      input.value = 'A verified sample transcript.';
      [...document.querySelectorAll('#transcript button')].find(button => button.textContent === 'Save edits').click();
    })()""")
    browser.wait_text("#notice", "edits saved")
    assert browser.evaluate("""(async () => {
      const link = document.querySelector('#transcript a[href$="format=srt"]');
      return (await (await fetch(link.href)).text()).includes('A verified sample transcript.');
    })()""")

    browser.evaluate("location.hash = '#speech'")
    browser.wait_text("#view h1", "Text-to-Speech")
    browser.evaluate("""document.querySelector('#tts textarea').value =
      'Welcome to VoiceMind. This audio was generated on a CPU.';
      document.querySelector('#tts button').click()""")
    browser.wait_text("#speech-result", "Download WAV")
    assert browser.evaluate("""(async () => {
      const url = document.querySelector('#speech-result a').href;
      const buffer = await (await fetch(url)).arrayBuffer();
      return new TextDecoder().decode(buffer.slice(0,4)) === 'RIFF' && buffer.byteLength > 44;
    })()""")
    browser.screenshot("speech")

    browser.evaluate("location.hash = '#guide'")
    browser.wait_text("#view h1", "How to use VoiceMind")
    browser.wait_text("#view", "Create processed copy")
    browser.screenshot("guide")

    browser.evaluate("location.hash = '#history'")
    browser.wait_text("#history-list", "Speech synthesis")

    browser.evaluate("location.hash = '#audio'")
    browser.wait_text("#view h1", "Audio & Transcription")
    browser.evaluate("document.querySelector('#record').click()")
    browser.wait_text("#record-status", "Recording")
    time.sleep(.6)
    browser.evaluate("document.querySelector('#record').click()")
    browser.wait_text("#record-preview", "Upload recording")
    browser.evaluate("document.querySelector('#record-preview button').click()")
    browser.wait_text("#notice", "Audio ready")

    browser.call("Emulation.setDeviceMetricsOverride", width=390, height=844,
                 deviceScaleFactor=1, mobile=True)
    browser.evaluate("location.hash = '#dashboard'")
    browser.wait_text("#models", "Piper")
    assert browser.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    print("Browser passed: dashboard, upload, real ASR, edits/SRT, real TTS, guide, history, simulated mic and mobile layout.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--chrome", default="google-chrome")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="voicemind-browser-", ignore_cleanup_errors=True) as temp:
        folder = Path(temp)
        fixture = folder / "VoiceMind sample.wav"
        synthesize("A short sample shows how voice mind transcribes a local recording.", 1, fixture)
        with subprocess.Popen([args.chrome, "--headless", "--no-sandbox",
                               "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                               "--remote-debugging-port=0", f"--user-data-dir={folder / 'profile'}",
                               "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
            try:
                port_file = folder / "profile" / "DevToolsActivePort"
                until(port_file.is_file)
                port = port_file.read_text().splitlines()[0]
                with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as response:
                    debugger = json.load(response)[0]["webSocketDebuggerUrl"]
                with connect(debugger, proxy=None, max_size=10 * 1024**2) as socket:
                    browser = Browser(socket)
                    run(browser, args.base, fixture)
                    browser.call("Browser.close")
                process.wait(timeout=10)
            finally:
                if process.poll() is None:
                    process.terminate()
