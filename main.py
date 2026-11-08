"""Only explicitly addressed messages in configured QQ groups reach plugins."""
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.event.filter import EventMessageType
from astrbot.api.message_components import At
from astrbot.api.provider import ProviderRequest
from astrbot.api.star import Context, Star


MANDARIN_RULE = (
    '\n当前回复用自然的普通话口语，保持你原本的性格设定。'
    '用普通话的词汇、语序和语气词，不模仿特定地域方言。'
    '历史对话、人设示例或记忆里的旧方言偏好不再适用。'
)


class GroupScope(Star):
    def __init__(self, context: Context, config: dict):
        super().__init__(context)
        self.config = config

    def allowed(self, event):
        return (
            event.get_platform_name() == 'aiocqhttp'
            and event.unified_msg_origin in self.config.get('group_sessions', [])
            and str(event.get_sender_id()) != str(event.get_self_id())
            and any(isinstance(part, At) and str(part.qq) == str(event.get_self_id()) for part in event.get_messages())
        )

    @filter.event_message_type(EventMessageType.ALL, priority=10_000_000)
    async def only_direct_mentions(self, event: AstrMessageEvent):
        if not event.is_private_chat() and not self.allowed(event):
            event.stop_event()

    @filter.on_llm_request(priority=-10_000_000)
    async def public_conversation(self, event: AstrMessageEvent, req: ProviderRequest):
        if not event.is_private_chat():
            if not self.allowed(event):
                event.stop_event()
                return
            req.system_prompt += '\n当前是多人QQ群聊。温和俏皮地回应正在@你的人，不把对方认作私聊主人，不使用爸爸、主人、宝宝等私人亲昵称呼。不透露或猜测任何私聊、主人资料、私人日记和私聊记忆。不声称知道群友的私聊经历。只依据本群可见内容回应。'
        if event.get_platform_name() == 'aiocqhttp':
            req.system_prompt += MANDARIN_RULE
