import hashlib
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import CICDToken


class CICDTokenAuthentication(BaseAuthentication):
    """CI/CD令牌认证"""

    def authenticate(self, request):
        # 从Authorization头获取token
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header:
            return None

        # 支持 Bearer <token> 或 X-API-Key 头
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()
        else:
            return None

        if not token:
            return None

        # 计算token哈希
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        try:
            cicd_token = CICDToken.objects.select_related('project', 'created_by').get(
                token_hash=token_hash,
                is_active=True,
            )
        except CICDToken.DoesNotExist:
            raise AuthenticationFailed('无效的CI/CD令牌')

        # 检查过期时间
        if cicd_token.expires_at and cicd_token.expires_at < timezone.now():
            raise AuthenticationFailed('CI/CD令牌已过期')

        # 更新最后使用时间
        cicd_token.last_used_at = timezone.now()
        cicd_token.save(update_fields=['last_used_at'])

        # 返回 (user, token) 元组
        # 使用令牌的创建者作为执行用户
        return (cicd_token.created_by, cicd_token)
