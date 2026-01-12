"""
Myra EU Captcha - Python Bindings
Copyright (c) 2026 Myra Security GmbH
See LICENSE for license.
"""
import asyncio
import httpx
import json
from typing import Any
from .config import MyraEuCaptchaClientConfig
from .models import MyraEuCaptchaResult
from .exceptions import ConfigurationError, map_httpx_exception

class MyraEuCaptchaClient:
    """Captcha Client for Myra EU Captcha."""

    def __init__(self, config: MyraEuCaptchaClientConfig):
        """ Myra EU Captcha Client.
        Handles server-side verification of Myra EU Captcha tokens. Supports
        optional backend failure suppression and configurable timeouts.

        Attributes:
            config (MyraEuCaptchaClientConfig): Client configuration
        """
        self._config:MyraEuCaptchaClientConfig = config
        if not self._config.sitekey:
            raise ConfigurationError("missing-sitekey")

        if not self._config.secret:
            raise ConfigurationError("missing-secret")

        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(
                connect=self._config.connect_timeout,
                read=self._config.read_timeout,
                write=self._config.write_timeout,
                pool=self._config.pool_timeout),
        )

    async def avalidate(self, token:str="", remote_addr:str="") -> MyraEuCaptchaResult:
        """Asynchronous interface to validate an eu-captcha-token response.
        Keyword Args:
            token (str, optional): Myra EU Captcha Token response. Defaults to ''.
            remote_addr (str, optional): Address of the remote client. Defaults to ''.
        """

        if token:
            data = {
                "sitekey":  self._config.sitekey,
                "secret":   self._config.secret,
                "remote":   remote_addr,
                "response": token,
            }

            try:
                _resp = await self._client.post(
                                self._config.verify_url,
                                json=data,
                            )
                response:dict[str,Any] = _resp.json()
                assert "success" in response, "malformed-json-response"
            except Exception as exc:
                mapped = map_httpx_exception(exc)
                if self._config.suppress_exceptions:
                    return MyraEuCaptchaResult.from_api({
                        "success": self._config.default_result_on_error,
                        "errors": [str(mapped)],
                    })
                raise mapped

            if not response['success']:
                response['errors'] = ['invalid-token']
            return MyraEuCaptchaResult.from_api(response)

        return MyraEuCaptchaResult.from_api({"errors":["missing-token"]})

    def validate(self, token:str="", remote_addr:str="") -> MyraEuCaptchaResult:
        """Synchronous interface to validate an eu-captcha-token response.
        Keyword Args:
            token (str, optional): Myra EU Captcha Token response. Defaults to ''.
            remote_addr (str, optional): Address of the remote client. Defaults to ''.
        """
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            return asyncio.run_coroutine_threadsafe(
                self.avalidate(token, remote_addr),
                loop
            ).result()
        else:
            return asyncio.run(self.avalidate(token, remote_addr))
