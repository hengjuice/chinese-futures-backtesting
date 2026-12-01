"""
Content API endpoints (News, YouTube, Media).
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class ContentMixin:
    """Mixin for Content API endpoints (News, YouTube, Media)."""
    
    # News endpoints
    
    @track_api_call
    def get_news(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        news_feed_id: Optional[int] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the latest news from the database.
        
        Rate limit: 20/minute
        
        Args:
            start (str, optional): Start date
            end (str, optional): End date
            news_feed_id (int, optional): Filter by news feed ID
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of news articles
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if news_feed_id:
            params["news_feed_id"] = news_feed_id
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/news", params=params, limit=limit)
    
    @track_api_call
    def get_news_summary(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        is_live: bool = True,
        source_type: str = "flux_ai",
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the latest news summary from the database.
        
        Rate limit: 20/minute
        
        Args:
            start (str, optional): Start date
            end (str, optional): End date
            is_live (bool): Filter by live status
            source_type (str): Source type (e.g., "flux_ai")
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of news summaries
        """
        params = {
            "is_live": is_live,
            "source_type": source_type,
            "search": search,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/news-summary", params=params, limit=limit)
    
    # YouTube endpoints
    
    @track_api_call
    def get_youtube_videos(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        video_type: Optional[str] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Fetch the list of YouTube videos from Onyx YouTube channel.
        
        Rate limit: 20/minute
        
        Args:
            start (str, optional): Start date
            end (str, optional): End date
            video_type (str, optional): Filter by video type
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of YouTube videos
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if video_type:
            params["video_type"] = video_type
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/youtube-videos", params=params, limit=limit)
    
    # Flux Media endpoints
    
    @track_api_call
    def get_media_genres(self, genre: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetch the list of video genres from Flux media channels.
        
        Rate limit: 20/minute
        
        Args:
            genre (str, optional): Filter by specific genre
            
        Returns:
            list: List of media genres with shows
        """
        params = {}
        
        if genre:
            params["genre"] = genre
        
        return self._get("/media-genres", params=params)
    
    @track_api_call
    def get_media_content(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        video_type: Optional[str] = None,
        platform_type: Optional[str] = None,
        video_source: Optional[str] = None,
        genre: Optional[str] = None,
        show: Optional[str] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Fetch the list of video content from Flux media channels.
        
        Rate limit: 20/minute
        
        Args:
            start (str, optional): Start date
            end (str, optional): End date
            video_type (str, optional): Filter by video type
            platform_type (str, optional): Filter by platform type
            video_source (str, optional): Filter by video source
            genre (str, optional): Filter by genre
            show (str, optional): Filter by show
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of media content
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if video_type:
            params["video_type"] = video_type
        if platform_type:
            params["platform_type"] = platform_type
        if video_source:
            params["video_source"] = video_source
        if genre:
            params["genre"] = genre
        if show:
            params["show"] = show
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/media-content", params=params, limit=limit)
