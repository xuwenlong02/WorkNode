"""Incremental escape filtering before truncating a display tail."""
class ControlFilter:
    def __init__(self):
        self.state = "text"

    def feed(self, text):
        output = []
        for char in text:
            state = self.state
            if state == "text":
                if char == "\x1b":
                    self.state = "escape"
                elif char in "\x9d\x90\x98\x9e\x9f":
                    self.state = "string"
                elif char == "\x9b":
                    self.state = "csi"
                else:
                    output.append(char)
            elif state == "escape":
                self.state = "csi" if char == "[" else "string" if char in "]P_X^" else "text"
            elif state == "csi":
                if "@" <= char <= "~":
                    self.state = "text"
            elif state == "string":
                if char in "\x07\x9c":
                    self.state = "text"
                elif char == "\x1b":
                    self.state = "string_escape"
            elif state == "string_escape":
                self.state = "text" if char == "\\" else "string_escape" if char == "\x1b" else "string"
        return "".join(output)
