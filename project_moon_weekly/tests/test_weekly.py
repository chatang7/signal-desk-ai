"""Offline tests. No Reddit, Steam, YouTube or Discord network is contacted."""
import datetime as dt
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / "weekly.py"
SPEC = importlib.util.spec_from_file_location("project_moon_weekly", SOURCE)
w = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(w)
NOW = dt.datetime(2026, 12, 6, 20, 23, tzinfo=w.KST)


def story(ident, source="steam", category=None, age=1, title=None, summary=None):
    date = NOW - dt.timedelta(days=age)
    return {
        "id": f"{source}:{ident}",
        "source": source,
        "category": category or ("공식 업데이트" if source == "steam" else "공식 방송"),
        "title": title or f"Project Moon update {ident}",
        "summary": summary or "Official change description with concrete patch context.",
        # Fixture-only, already verified points; production must extract these
        # from the official notice or visual evidence before publishing.
        "keyPoints": ["공식 패치에서 특정 대상의 스킬 조준 오류가 수정될 예정이라고 안내했습니다."],
        "url": (f"https://store.steampowered.com/news/app/1973530/view/{ident}"
                if source == "steam" else f"https://www.youtube.com/watch?v=aaaaaaaa{ident:03d}"),
        "published": date.isoformat(),
        "timestamp": date,
    }


class WeeklyTests(unittest.TestCase):
    def test_no_official_updates_means_no_fabricated_digest(self):
        result = w.process(NOW, w.empty_state(), [], [], [], preview=True)
        self.assertEqual(result["status"], "no_official_news")

    def test_official_steam_news_parsed_without_guessing_dates(self):
        fresh = NOW - dt.timedelta(days=2)
        older = NOW - dt.timedelta(days=10)
        packet = {"appnews": {"newsitems": [
            {"gid": "100", "title": "2026 Winter Update",
             "contents": "Added new content and fixed <b>several bugs</b>.",
             "date": fresh.timestamp(),
             "url": "https://store.steampowered.com/news/app/1973530/view/100"},
            {"gid": "old", "title": "Older patch",
             "contents": "Old", "date": older.timestamp(),
             "url": "https://store.steampowered.com/news/app/1973530/view/old"},
            {"gid": "evil", "title": "Fake external notice",
             "contents": "Bad link", "date": fresh.timestamp(),
             "url": "https://evil.example.net/phishing"},
        ]}}
        with patch.object(w, "fetch", return_value=json.dumps(packet).encode()) as f:
            items = w.collect_steam(NOW, fetcher=f)
        self.assertEqual(len(items), 1)
        self.assertIn("fixed several bugs", items[0]["summary"])
        self.assertEqual(items[0]["id"], "steam:100")

    def test_youtube_video_rss_does_not_claim_it_read_the_transcript(self):
        xml = b'''<feed xmlns="http://www.w3.org/2005/Atom"
            xmlns:yt="http://www.youtube.com/xml/schemas/2015">
            <entry><title>[DevStream] New upcoming roadmap</title>
            <yt:videoId>abcde123456</yt:videoId>
            <published>2026-12-03T10:00:00+00:00</published></entry>
            <entry><title>old PV</title><yt:videoId>abcde654321</yt:videoId>
            <published>2026-11-01T10:00:00+00:00</published></entry>
            </feed>'''
        items = w.collect_youtube(NOW, fetcher=lambda url: xml)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["category"], "공식 방송")
        self.assertIn("확인할 수 없어", items[0]["summary"])
        self.assertEqual(items[0]["url"], "https://www.youtube.com/watch?v=abcde123456")

    def test_reddit_posts_are_from_public_community_not_generated_quotes(self):
        xml = b'''<feed xmlns="http://www.w3.org/2005/Atom">
          <entry><title>Players discuss the new patch</title>
          <published>2026-12-04T00:00:00+00:00</published>
          <link href="https://www.reddit.com/r/limbuscompany/comments/abcd123/thread/" /></entry>
          <entry><title>Phishing link</title>
          <published>2026-12-04T00:00:00+00:00</published>
          <link href="https://bad.example.com/comments/abc" /></entry></feed>'''
        items = w.collect_reddit(NOW, fetcher=lambda url: xml)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Players discuss the new patch")

    def test_reddit_failure_is_optional(self):
        with patch.object(w, "fetch", side_effect=OSError("blocked")) as f:
            self.assertEqual(w.collect_reddit(NOW, fetcher=f), [])

    def test_steam_forum_is_visible_community_fallback(self):
        sample = ('<div class="forum_topic">'
                  '<a class="forum_topic_overlay" href="https://steamcommunity.com/app/'
                  '1973530/discussions/0/123456789001/"></a>'
                  '<div class="forum_topic_name">Players discuss the latest update</div>'
                  '</div>').encode("utf-8")
        def get(url):
            if "xml=1" in url:
                return b"<html>no rss</html>"
            return sample
        topics = w.collect_steam_forum(NOW, fetcher=get)
        self.assertEqual(len(topics), 1)
        self.assertEqual(topics[0]["source"], "steam_forum")
        self.assertIn("Players discuss", topics[0]["title"])
        self.assertTrue(w.official_url(topics[0]["url"], "steam_forum"))

    def test_forum_discussion_titles_are_not_fake_comments(self):
        official = [story(100, "steam", title="2026 Patch Announcement")]
        forum = [{"title": "Fan questions about the update", "source": "steam_forum",
                  "url": "https://steamcommunity.com/app/1973530/discussions/0/1000000001/"}]
        payload, items = w.build_payload(official, [], forum, NOW)
        text = payload["embeds"][0]["description"]
        self.assertIn("팬 토론", text)
        self.assertIn("공개 게시물 제목 기반", text)
        self.assertIn("전체 이용자 여론은 아님", text)
        self.assertIn("실제 유저 발언 아님", text)

    def test_official_steam_cdn_url_from_api_is_allowed(self):
        official = "https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/12345"
        self.assertTrue(w.official_url(official, "steam"))
        self.assertFalse(w.official_url(
            "https://steamstore-a.akamaihd.net.evil.org/news/externalpost/1", "steam"))

    def test_weekly_post_is_one_discord_message_with_multiple_official_items(self):
        notices = [story(i, title=f"Update No {i} for players") for i in range(5)]
        streams = [story(8, "youtube", title="[DevStream] Roadmap")]
        streams[0]["verifiedBroadcastPoints"] = ["공식 방송 발언을 검증한 내용"]
        community = [{"title": "Players discuss roadmap",
                      "url": "https://www.reddit.com/r/limbuscompany/comments/abcd123/thread/"}]
        payload, selected = w.build_payload(notices, streams, community, NOW)
        self.assertEqual(len(payload["embeds"]), 1)
        self.assertEqual(len(selected), 3)
        self.assertTrue(any(x["source"] == "youtube" for x in selected))
        description = payload["embeds"][0]["description"]
        for i in range(1, 4):
            self.assertIn(f"**{i}.", description)
        self.assertIn("팬 토론", description)
        self.assertIn("창작 댓글", description)
        self.assertIn("실제 유저 발언 아님", description)
        self.assertLessEqual(len(w.fan_comments(selected, NOW)), 2)
        self.assertIn("파우스트", description)
        self.assertIn("히스클리프", description)
        self.assertLessEqual(len(description), 4096)
        self.assertEqual(payload["allowed_mentions"], {"parse": []})

    def test_unavailable_community_is_not_replaced_with_fake_opinions(self):
        payload, selected = w.build_payload([story(1)], [], [], NOW)
        self.assertEqual(len(selected), 1)
        self.assertIn("확인 가능한 공개 반응 없음",
                      payload["embeds"][0]["description"])
        self.assertIn("실제 유저 발언 아님", payload["embeds"][0]["description"])

    def test_preview_never_sends_even_with_webhook_key(self):
        def forbid(*args):
            raise AssertionError("Preview must never send")
        state = w.empty_state()
        result = w.process(NOW, state, [story(1)], [], [], secret="not-used",
                           preview=True, sender=forbid)
        self.assertEqual(result["status"], "preview")
        self.assertEqual(state, w.empty_state())

    def test_real_send_is_once_per_korean_iso_week(self):
        state = w.empty_state()
        sent = []
        def fake(url, payload):
            sent.append(payload)
            return "123456789012345678"
        key = "https://discord.com/api/webhooks/123456789/secure_token"
        result = w.process(NOW, state, [story(1), story(2)], [], [],
                           secret=key, preview=False, sender=fake)
        self.assertEqual(result["status"], "sent")
        self.assertEqual(result["stories"], 2)
        self.assertEqual(len(sent), 1)
        self.assertEqual(state["lastWeek"], w.week_key(NOW))
        self.assertEqual(len(state["history"]), 1)
        repeated = w.process(NOW+dt.timedelta(minutes=30), state, [story(3)], [], [],
                             secret=key, preview=False, sender=fake)
        self.assertEqual(repeated["status"], "already_sent")
        self.assertEqual(len(sent), 1)
        self.assertEqual(len(state["history"]), 1)

    def test_unconfirmed_delivery_does_not_write_weekly_state(self):
        state = w.empty_state()
        def fail(*args):
            raise RuntimeError("Discord timeout")
        with self.assertRaises(RuntimeError):
            w.process(NOW, state, [story(1)], [], [],
                      secret="https://discord.com/api/webhooks/123456789/token",
                      preview=False, sender=fail)
        self.assertEqual(state["history"], [])
        self.assertEqual(state["lastWeek"], "")

    def test_input_link_domains_and_webhook_are_strict(self):
        self.assertTrue(w.official_url(
            "https://store.steampowered.com/news/app/1973530/view/1", "steam"))
        self.assertFalse(w.official_url("https://steamcommunity.com.evil.com/news", "steam"))
        self.assertFalse(w.official_url("http://www.youtube.com/watch?v=abc", "youtube"))
        self.assertFalse(w.official_url("https://reddit.com/r/other/comments/abc", "reddit"))
        for bad in (
            "https://discord.com.evil.org/api/webhooks/123/token",
            "http://discord.com/api/webhooks/123/token",
            "https://discord.com/api/webhooks/123/token?extra=1",
        ):
            with self.assertRaises(ValueError):
                w.webhook_endpoint(bad)

    def test_only_verified_dates_are_used(self):
        self.assertFalse(w.within_week(None, NOW))
        self.assertTrue(w.within_week(NOW-dt.timedelta(days=6), NOW))
        self.assertFalse(w.within_week(NOW-dt.timedelta(days=9), NOW))
        self.assertFalse(w.within_week(NOW+dt.timedelta(days=1), NOW))

    def test_steam_image_placeholders_are_removed_from_news_excerpt(self):
        text = ("[img]{STEAM_CLAN_IMAGE}/43587230/image.png[/img] "
                "{STEAM_CLAN_IMAGE}/43587230/second.webp "
                "[b]Balance[/b] changes are listed below.")
        cleaned = w.clean(text)
        self.assertNotIn("STEAM_CLAN_IMAGE", cleaned)
        self.assertNotIn(".png", cleaned)
        self.assertIn("Balance changes", cleaned)

    def test_youtube_official_description_is_not_a_transcript(self):
        xml = b'''<feed xmlns="http://www.w3.org/2005/Atom"
            xmlns:yt="http://www.youtube.com/xml/schemas/2015"
            xmlns:media="http://search.yahoo.com/mrss/">
            <entry><title>[DevStream] Future content</title>
            <yt:videoId>abcde123456</yt:videoId>
            <published>2026-12-03T10:00:00+00:00</published>
            <media:group><media:description>Official stream announcement:
              Future content direction and plans for the game's management
              will be discussed. These are official description details.
            </media:description></media:group></entry></feed>'''
        items = w.collect_youtube(NOW, fetcher=lambda url: xml)
        self.assertEqual(len(items), 1)
        self.assertIn("공식 영상 설명란", items[0]["summary"])
        self.assertIn("방송 발언 전사가 아님", items[0]["summary"])

    def test_short_korean_headlines_and_summaries_never_echo_english_excerpt(self):
        item = story(20, title="2026, Dec. 3rd Scheduled Update Notice",
                     summary="{STEAM_CLAN_IMAGE}/43587230/abcd1234.png")
        self.assertIn("12월 3일", w.korean_headline(item))
        item.pop("keyPoints")
        self.assertEqual(w.korean_summary(item), "")  # no made-up details for image-only notices
        self.assertNotIn("Scheduled", w.korean_headline(item))
        self.assertNotIn("STEAM", w.korean_summary(item))
        stream = story(21, source="youtube", title="[DevStream] 도상구축 – 향후 장기적 개선 방향 설명")
        self.assertIn("도상구축", w.korean_headline(stream))
        stream.pop("keyPoints")
        self.assertEqual(w.korean_summary(stream), "")  # no invented stream transcription
        ego = story(22, title="Notice: Upcoming Updates to Identity Trait Keywords and E.G.O Synergies",
                    summary="The E.G.O Threadspinning Tier 5 content will be updated every 2 weeks.")
        self.assertIn("E.G.O", w.korean_headline(ego))
        ego.pop("keyPoints")
        self.assertEqual(w.korean_summary(ego), "")  # older plan cannot stand alone

    def test_prioritize_two_updates_and_one_broadcast_over_repeated_stream_notice(self):
        update = story(23, title="2026 Dec. 3 Scheduled Update Notice")
        ego = story(24, title="Notice: Upcoming Updates to Identity Trait Keywords and E.G.O Synergies")
        announced_stream = story(25, title="Livestream Scheduled for Nov. 30th",
                                 category="공식 방송·공지")
        broadcast = story(26, source="youtube", title="[DevStream] Roadmap",
                          category="공식 방송")
        broadcast["verifiedBroadcastPoints"] = ["검증된 방송 요점"]
        selected = w.choose_news([announced_stream, update, ego], [broadcast])
        self.assertEqual(len(selected), 3)
        self.assertEqual(sum(x["source"] == "steam" for x in selected), 2)
        self.assertIn("youtube:26", {x["id"] for x in selected})
        self.assertNotIn(announced_stream["id"], {x["id"] for x in selected})

    def test_extract_only_official_steam_news_images(self):
        raw = ('[img]{STEAM_CLAN_IMAGE}/43587230/abcdef1234567890.png[/img]'
               ' <img src="{STEAM_CLAN_IMAGE}/43587230/abcdef1234567890.png">'
               ' [img]https://evil.example.com/fake.jpg[/img]')
        imgs = w.steam_image_candidates(raw)
        self.assertEqual(imgs, [
            "https://clan.akamai.steamstatic.com/images/43587230/abcdef1234567890.png"
        ])
        self.assertEqual(w.steam_image_candidates("No image here"), [])

    def test_news_card_attaches_one_approved_image_without_secondary_messages(self):
        news = [story(31, title="2026 Dec. 3 Scheduled Update Notice")]
        image = "https://clan.akamai.steamstatic.com/images/43587230/abcdef1234567890.png"
        payload, chosen = w.build_payload(
            news, [], [], NOW, include_image=True,
            image_resolver=lambda items: (image, "Steam 공식 공지 이미지"))
        self.assertEqual(len(payload["embeds"]), 1)
        self.assertEqual(payload["embeds"][0]["image"], {"url": image})
        self.assertIn("사진:", payload["embeds"][0]["footer"]["text"])
        self.assertLessEqual(len(payload["embeds"][0]["description"]), w.MAX_EMBED_DESCRIPTION)
        self.assertLessEqual(len(chosen), 3)

    def test_images_are_skipped_if_url_untrusted_or_unavailable(self):
        news = [story(32)]
        payload, _ = w.build_payload(
            news, [], [], NOW, include_image=True,
            image_resolver=lambda items: ("https://evil.example.com/cover.jpg", "No"))
        self.assertNotIn("image", payload["embeds"][0])
        self.assertEqual(w.safe_image_url("http://clan.akamai.steamstatic.com/a.png"), "")
        self.assertEqual(w.safe_image_url("https://clan.akamai.steamstatic.com.evil.org/x.jpg"), "")
        item = {**news[0], "officialImages": [
            "https://clan.akamai.steamstatic.com/images/43587230/abcdef1234567890.png"]}
        selected, source = w.resolve_cover_image([item], validator=lambda url: True)
        self.assertEqual(selected, item["officialImages"][0])
        self.assertIn("Steam", source)
        self.assertEqual(w.resolve_cover_image([item], validator=lambda url: False), ("", ""))

    def test_editorial_limits_comments_and_real_reactions_to_one_each(self):
        items = [story(i) for i in range(6)]
        community = [
            {"title": "KR fans EN fans sentiment difference on the stream today is quite big.",
             "url": "https://steamcommunity.com/app/1973530/discussions/0/1234/",
             "source": "steam_forum"},
            {"title": "other discussion",
             "url": "https://steamcommunity.com/app/1973530/discussions/0/4321/",
             "source": "steam_forum"},
        ]
        payload, selected = w.build_payload(items, [], community, NOW)
        text = payload["embeds"][0]["description"]
        self.assertEqual(len(selected), 3)
        self.assertIn("한국·해외 팬의 반응 차이", text)
        self.assertNotIn("other discussion", text)
        self.assertEqual(len(w.fan_comments(selected, NOW)), 2)
        self.assertIn("창작 댓글", text)

    def test_korean_ai_summary_requires_exact_evidence_and_valid_numbers(self):
        from io import BytesIO
        sample = story(9, title="Dec 3rd maintenance",
                       summary="The official patch will fix an issue with skill targeting. "
                               "Maintenance is scheduled for December 3rd.")
        excerpt = sample["summary"][:49]
        summary = "공식 공지에 따르면 스킬 조준 문제를 수정하는 패치가 예정되어 있어요."
        response = json.dumps({"summaries": [{
            "id": sample["id"], "summary": summary,
            "evidence": excerpt
        }]}, ensure_ascii=False)
        wrapper = {"candidates": [{"content": {"parts": [{"text": response}]}}]}
        class MockResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return json.dumps(wrapper, ensure_ascii=False).encode()
        calls = []
        def fake(req, timeout=0):
            calls.append(req)
            return MockResponse()
        self.assertEqual(w.enrich_korean_summaries([sample], "test-key", requester=fake), 1)
        self.assertEqual(sample["summary"], summary)
        self.assertEqual(len(calls), 1)

    def test_korean_summary_rejects_fake_evidence_and_invented_benchmark(self):
        sample = story(10, summary="The official update adjusts one character skill.")
        sample_id = sample["id"]
        first = json.dumps({"summaries": [{
            "id": sample_id,
            "summary": "공식 공지에서 확인되지 않은 성능 27퍼센트 향상이 발표됐다고 합니다.",
            "evidence": sample["summary"][:35]
        }]}, ensure_ascii=False)
        second = json.dumps({"summaries": [{
            "id": sample_id, "summary": "공식 공지가 스킬 조정을 언급하고 있어요.",
            "evidence": "Unrelated made-up evidence phrase"
        }]}, ensure_ascii=False)
        class MockResponse:
            def __init__(self, data):
                self.data = data
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return json.dumps({"candidates": [{"content": {"parts": [
                    {"text": self.data}]}}]}, ensure_ascii=False).encode()
        for text in (first, second):
            original = dict(sample)
            self.assertEqual(
                w.enrich_korean_summaries([original], "test-key",
                    requester=lambda req, timeout=0: MockResponse(text)), 0)
            self.assertEqual(original["summary"], sample["summary"])

    def test_later_official_correction_supersedes_original_synergy_proposal(self):
        old = story(51, title="Notice: Upcoming Updates to Identity Trait Keywords and E.G.O Synergies",
                    age=5)
        replacement = story(
            52, title="Regarding Schemacraft and E.G.O Synergies Going Forward.",
            summary="After an internal discussion, we have decided to cancel the changes shared with the Nov. 26th update.",
            age=4)
        self.assertTrue(w.superseded_by_followup(old, [old, replacement]))
        self.assertFalse(w.superseded_by_followup(replacement, [old, replacement]))
        selected = w.choose_news([old, replacement], [])
        self.assertIn(replacement["id"], [i["id"] for i in selected])
        self.assertNotIn(old["id"], [i["id"] for i in selected])

    def test_metadata_only_announcements_cannot_fill_article_quota(self):
        notice = story(53, title="2026 Dec. 3rd Scheduled Update Notice",
                       summary="")
        notice.pop("keyPoints")
        stream = story(54, source="youtube", title="[DevStream] New gameplay")
        stream.pop("keyPoints")
        self.assertFalse(w.korean_summary(notice))
        self.assertFalse(w.korean_summary(stream))
        article, chosen = w.build_payload([notice], [stream], [], NOW)
        self.assertIsNone(article)
        self.assertEqual(chosen, [])

    def test_multimodal_official_image_yields_actionable_fact_and_evidence(self):
        notice = story(55, title="2026 Dec. 3rd Scheduled Update Notice", summary="")
        notice.pop("keyPoints")
        notice["officialImages"] = [
            "https://clan.akamai.steamstatic.com/images/43587230/abcdef1234567890.png"]
        response = {"summaries": [{
            "id": notice["id"],
            "headline": "12월 3일 도상구축에 새 보스와 도상 추가",
            "points": [
                "12월 3일 정기 점검에서 도상구축에 신규 보스와 제6도상을 추가합니다.",
                "도상구축 패스 상한을 40레벨로 확장하고 추가 업적을 제공합니다."
            ],
            "evidence": "12월 3일 제6도상 신규 보스 패스 40레벨",
            "evidenceSource": "image"
        }]}
        class Fake:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return json.dumps({"candidates": [{"content": {"parts": [
                    {"text": json.dumps(response, ensure_ascii=False)}
                ]}}]}, ensure_ascii=False).encode()
        transmitted = []
        def fake_request(req, timeout):
            transmitted.append(json.loads(req.data))
            return Fake()
        accepted = w.enrich_korean_summaries(
            [notice], "key", requester=fake_request,
            image_loader=lambda url: ("image/png", "AQIDBA=="))
        self.assertEqual(accepted, 1)
        self.assertEqual(len(notice["keyPoints"]), 2)
        self.assertEqual(notice["evidenceSource"], "image")
        self.assertTrue(w.actionable_detail(w.korean_summary(notice).split("\n")[0][2:]))
        self.assertTrue(any("inline_data" in part for part in
                            transmitted[0]["contents"][0]["parts"]))

    def test_image_evidence_cannot_introduce_unquoted_numbers(self):
        item = story(56, title="Patch Notice", summary="")
        item.pop("keyPoints")
        item["officialImages"] = [
            "https://clan.akamai.steamstatic.com/images/43587230/abcdef1234567890.png"]
        reply = {"summaries": [{
            "id": item["id"], "headline": "도상구축 신규 진행 방식",
            "points": ["도상구축 패스 상한을 확인되지 않은 777레벨로 늘립니다."],
            "evidence": "도상구축 패스 레벨 확장 안내",
            "evidenceSource": "image",
        }]}
        class Fake:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return json.dumps({"candidates": [{"content": {"parts": [
                    {"text": json.dumps(reply, ensure_ascii=False)}
                ]}}]}, ensure_ascii=False).encode()
        self.assertEqual(w.enrich_korean_summaries(
            [item], "key", requester=lambda req, timeout: Fake(),
            image_loader=lambda url: ("image/png", "AQIDBA==")), 0)
        self.assertNotIn("keyPoints", item)

    def test_korean_api_disabled_by_default(self):
        original = story(15)
        def no_network(*args, **kwargs):
            raise AssertionError("No request permitted")
        self.assertEqual(w.enrich_korean_summaries([original], "", requester=no_network), 0)

    def test_message_mentions_are_neutralized(self):
        item = story(2, title="Urgent @everyone announcement",
                     summary="This update mentions @here and <@123456>.")
        payload, _ = w.build_payload([item], [], [], NOW)
        rendered = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn("@everyone", rendered)
        self.assertNotIn("@here", rendered)
        self.assertNotIn("<@123456>", rendered)

    def test_long_editorial_stays_within_discord_embed_budget(self):
        notices = [story(i, title="PATCH "*40, summary="This is the official patch text. "*45)
                   for i in range(10)]
        community = [
            {"title": "Discussion "*25,
             "url": f"https://www.reddit.com/r/limbuscompany/comments/abcd{i}/thread/"}
            for i in range(5)
        ]
        payload, chosen = w.build_payload(notices, [], community, NOW)
        self.assertLessEqual(len(payload["embeds"][0]["description"]), 4096)
        self.assertLessEqual(len(chosen), 3)


if __name__ == "__main__":
    unittest.main()
