import logging
import time
from dataclasses import dataclass
from typing import Optional

import requests

from backend.app.security import UnsafeUrlError, validate_public_url

from .normalizer import UrlNormalizer


@dataclass
class FetchResult:
    url: str
    normalized_url: str
    success: bool
    content: Optional[str]
    status_code: Optional[int]
    error_message: Optional[str] = None


class PageFetcher:
    def __init__(
        self,
        timeout: int = 10,
        max_retries: int = 2,
        backoff_factor: float = 0.5,
        user_agent: str = "web-crawler-search-engine",
        max_content_bytes: int = 5_000_000,
    ):
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.user_agent = user_agent
        self.max_content_bytes = max_content_bytes
        self.logger = logging.getLogger(__name__)

    def fetch(self, url: str) -> FetchResult:
        try:
            normalized_url = validate_public_url(url)
        except UnsafeUrlError as exc:
            self.logger.warning("Rejected unsafe crawler URL %s: %s", url, exc)
            return FetchResult(
                url=url,
                normalized_url=UrlNormalizer.normalize(url),
                success=False,
                content=None,
                status_code=None,
                error_message=str(exc),
            )
        last_error = None

        for attempt in range(1, self.max_retries + 2):
            try:
                response = self._get_with_safe_redirects(normalized_url)
                status_code = response.status_code

                if response.ok:
                    raw_content = getattr(response, "content", None)
                    if isinstance(raw_content, (bytes, bytearray)):
                        content_size = len(raw_content)
                    else:
                        content_size = len(response.text.encode("utf-8"))

                    if content_size > self.max_content_bytes:
                        error_message = (
                            f"content exceeds {self.max_content_bytes} bytes"
                        )
                        self.logger.warning(
                            "Fetch rejected %s: %s", normalized_url, error_message
                        )
                        return FetchResult(
                            url=url,
                            normalized_url=normalized_url,
                            success=False,
                            content=None,
                            status_code=status_code,
                            error_message=error_message,
                        )

                    return FetchResult(
                        url=url,
                        normalized_url=normalized_url,
                        success=True,
                        content=response.text,
                        status_code=status_code,
                    )

                error_message = f"HTTP {status_code}"
                self.logger.warning(
                    "Fetch failed %s (%s): %s",
                    normalized_url,
                    status_code,
                    error_message,
                )

                if attempt <= self.max_retries and status_code >= 500:
                    self._sleep_backoff(attempt)
                    continue

                return FetchResult(
                    url=url,
                    normalized_url=normalized_url,
                    success=False,
                    content=None,
                    status_code=status_code,
                    error_message=error_message,
                )

            except UnsafeUrlError as exc:
                return FetchResult(
                    url=url,
                    normalized_url=normalized_url,
                    success=False,
                    content=None,
                    status_code=None,
                    error_message=str(exc),
                )
            except requests.RequestException as exc:
                last_error = str(exc)
                self.logger.warning("Fetch exception for %s: %s", normalized_url, exc)
                if attempt <= self.max_retries:
                    self._sleep_backoff(attempt)
                    continue

        return FetchResult(
            url=url,
            normalized_url=normalized_url,
            success=False,
            content=None,
            status_code=None,
            error_message=last_error,
        )

    def _get_with_safe_redirects(self, url: str) -> requests.Response:
        current_url = url
        for _ in range(4):
            response = requests.get(
                current_url,
                timeout=self.timeout,
                headers={"User-Agent": self.user_agent},
                allow_redirects=False,
            )
            if response.status_code not in {301, 302, 303, 307, 308}:
                return response

            location = response.headers.get("Location")
            if not location:
                return response
            next_url = UrlNormalizer.normalize(
                requests.compat.urljoin(current_url, location)
            )
            current_url = validate_public_url(next_url)

        raise UnsafeUrlError("Crawler redirect limit exceeded")

    def _sleep_backoff(self, attempt: int) -> None:
        delay = self.backoff_factor * (2 ** (attempt - 1))
        self.logger.debug("Retrying after %.1f seconds", delay)
        time.sleep(delay)
