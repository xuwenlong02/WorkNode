from .models import list_models


async def read_status(config):
    models = await list_models(config)
    return ('green' if models else 'yellow',
            f'DevEco 本地服务可用（{len(models)} 个模型）',
            '连接检测不调用模型。首次使用请在相同受管目录运行 DevEco 登录/协议初始化；第三方模型也需完成产品协议。')
