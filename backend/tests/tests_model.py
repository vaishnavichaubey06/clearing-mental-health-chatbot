from app.models import Conversation, Message, User


def test_conversation_cascade_deletes_messages(db):
    user = User(email="a@example.com", name="A", password_hash="not-a-real-hash")
    conv = Conversation(user=user, title="Hello")
    conv.messages.append(Message(role="user", content="hi"))
    conv.messages.append(Message(role="assistant", content="hello"))
    db.add(user)
    db.commit()
    assert db.query(Message).count() == 2

    db.delete(conv)
    db.commit()
    assert db.query(Message).count() == 0
    assert db.query(User).count() == 1