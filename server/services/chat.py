import time
from dataclasses import asdict, dataclass


@dataclass
class Message:
    id: str
    sender: str
    senderDevice: str
    text: str
    timestamp: float
    read: bool = False


messages: list[Message] = []
MAX_MESSAGES = 500
_msg_counter = 0


def send_message(sender: str, sender_device: str, text: str) -> dict:
    global _msg_counter
    _msg_counter += 1
    msg = Message(
        id=str(_msg_counter),
        sender=sender,
        senderDevice=sender_device,
        text=text.strip(),
        timestamp=time.time(),
    )
    messages.append(msg)
    if len(messages) > MAX_MESSAGES:
        messages.pop(0)
    return asdict(msg)


def get_messages(since: float = 0, limit: int = 100) -> list:
    if since:
        filtered = [m for m in messages if m.timestamp > since]
    else:
        filtered = messages
    return [asdict(m) for m in filtered[-limit:]]


def mark_read(message_ids: list):
    for msg in messages:
        if msg.id in message_ids:
            msg.read = True


def get_unread_count() -> int:
    return sum(1 for m in messages if not m.read)


def clear_messages():
    messages.clear()
