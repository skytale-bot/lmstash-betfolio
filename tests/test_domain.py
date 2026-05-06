from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from betfolio.app import create_service
from betfolio.db import Database
from betfolio.domain import ValidationError


def test_create_and_update_bet(service):
    bet = service.create_bet("Launch Radar")

    assert bet["slug"] == "launch-radar"
    assert bet["stage"] == "problem"
    assert bet["audience"] == ""

    updated = service.update_bet(
        "launch-radar",
        audience="solo founders",
        pain="launching into silence",
        price_hypothesis="$19/mo",
        primary_channel="direct-outreach",
        next_marketing_action="DM 20 builders",
    )

    assert updated["audience"] == "solo founders"
    assert updated["primary_channel"] == "direct-outreach"
    assert service.get_active_hypothesis("launch-radar")["audience"] == "solo founders"


def test_create_bet_creates_initial_hypothesis(service):
    service.create_bet("Hypothesis One", audience="builders")

    hypotheses = service.list_hypotheses("hypothesis-one")

    assert len(hypotheses) == 1
    assert hypotheses[0]["version"] == 1
    assert hypotheses[0]["status"] == "active"
    assert hypotheses[0]["audience"] == "builders"


def test_bootstrap_rejects_pre_auth_database(tmp_path):
    db = Database(tmp_path / "betfolio.sqlite3")
    with db.connect() as conn:
        conn.execute(
            """
            CREATE TABLE bets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                audience TEXT NOT NULL DEFAULT '',
                pain TEXT NOT NULL DEFAULT '',
                price_hypothesis TEXT NOT NULL DEFAULT '',
                primary_channel TEXT NOT NULL DEFAULT ''
            )
            """
        )
        conn.execute("CREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        conn.execute(
            """
            CREATE TABLE signal_tags (
                signal_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL REFERENCES tags(id)
            )
            """
        )
        conn.execute(
            """
            INSERT INTO bets (slug, name, audience, pain, price_hypothesis, primary_channel)
            VALUES ('legacy-bet', 'Legacy Bet', 'founders', 'manual tracking', '$9', 'seo')
            """
        )
        conn.execute("INSERT INTO tags (id, name) VALUES (1, 'legacy')")
        conn.execute("INSERT INTO signal_tags (signal_id, tag_id) VALUES (1, 1)")

    with pytest.raises(RuntimeError, match="fresh SQLite database"):
        create_service(db.path)


def test_stage_gate_blocks_build_without_market_evidence(service):
    service.create_bet("Quiet Builder")

    with pytest.raises(ValidationError) as exc:
        service.advance_stage("quiet-builder", "tiny-build")

    assert "price_hypothesis" in exc.value.missing
    assert "primary_channel" in exc.value.missing
    assert "exposure evidence" in exc.value.missing


def test_stage_gate_allows_build_after_required_evidence(service):
    service.create_bet("Launch Radar")
    service.update_bet(
        "launch-radar",
        audience="solo founders",
        pain="launching into silence",
        price_hypothesis="$19/mo",
        primary_channel="direct-outreach",
        next_marketing_action="DM 20 builders",
        build_budget=8,
    )
    service.log_exposure("launch-radar", channel="direct-outreach")

    advanced = service.advance_stage("launch-radar", "tiny-build")

    assert advanced["stage"] == "tiny-build"


def test_pivot_archives_current_hypothesis_and_scopes_new_evidence(service):
    service.create_bet("Pivotable")
    service.update_bet(
        "pivotable",
        audience="solo founders",
        pain="launching into silence",
        price_hypothesis="$19/mo",
        primary_channel="direct-outreach",
        next_marketing_action="DM 20 builders",
        build_budget=8,
    )
    first_exposure = service.log_exposure("pivotable", channel="direct-outreach")

    pivot = service.pivot_bet(
        "pivotable",
        pivot_reason="Found stronger buyer pain",
        outcome="Replies were curious but unpaid",
        audience="micro SaaS founders",
        primary_channel="seo",
    )
    second_exposure = service.log_exposure("pivotable", channel="seo")
    hypotheses = service.list_hypotheses("pivotable")

    assert pivot["active_hypothesis"]["version"] == 2
    assert pivot["active_hypothesis"]["audience"] == "micro SaaS founders"
    assert [hypothesis["status"] for hypothesis in hypotheses] == ["active", "archived"]
    assert (
        first_exposure["exposure"]["hypothesis_id"] != second_exposure["exposure"]["hypothesis_id"]
    )
    assert service.list_exposures("pivotable", limit=10) == [second_exposure["exposure"]]


def test_pivot_requires_reason_and_new_evidence(service):
    service.create_bet("Invalid Pivot")

    with pytest.raises(ValidationError) as missing_reason:
        service.pivot_bet("invalid-pivot", pivot_reason="", audience="founders")

    with pytest.raises(ValidationError) as missing_evidence:
        service.pivot_bet("invalid-pivot", pivot_reason="Need sharper ICP")

    assert "pivot_reason" in missing_reason.value.missing
    assert "hypothesis evidence" in missing_evidence.value.missing


def test_tags_are_normalized_deduplicated_and_validated(service):
    first = service.create_tag("audience", "#Solo Founders")
    second = service.create_tag("audience", "solo founders")

    assert first == second
    assert first == {"kind": "audience", "slug": "solo-founders", "name": "solo-founders"}
    assert [tag["slug"] for tag in service.list_tags("audience")].count("solo-founders") == 1
    with pytest.raises(ValidationError) as exc:
        service.create_tag("invalid", "Founders")
    assert "tag_kind" in exc.value.missing


def test_hypothesis_tags_survive_pivot_and_replacements(service):
    service.create_bet("Tagged Pivot")
    service.set_hypothesis_tags(
        "tagged-pivot",
        audience_tags=["solo founders"],
        channel_tags=["direct outreach"],
    )

    copied = service.pivot_bet(
        "tagged-pivot",
        pivot_reason="Testing narrower pain",
        audience="bootstrapped founders",
    )
    replaced = service.pivot_bet(
        "tagged-pivot",
        pivot_reason="Testing search intent",
        primary_channel="seo",
        audience_tags=["micro saas"],
        channel_tags=["seo"],
    )
    hypotheses = service.list_hypotheses("tagged-pivot")

    assert {tag["slug"] for tag in copied["active_hypothesis"]["tags"]} == {
        "solo-founders",
        "direct-outreach",
    }
    assert {tag["slug"] for tag in replaced["active_hypothesis"]["tags"]} == {"micro-saas", "seo"}
    archived_tags = {tag["slug"] for tag in hypotheses[1]["tags"]}
    assert archived_tags == {"solo-founders", "direct-outreach"}


def test_exposures_and_signals_accept_tags(service):
    service.create_bet("Tagged Evidence")

    exposure = service.log_exposure(
        "tagged-evidence",
        channel="reddit",
        audience_tags=["indie hackers"],
        channel_tags=["reddit"],
    )
    signal = service.record_signal(
        "tagged-evidence",
        kind="signup",
        audience_tags=["indie hackers"],
        channel_tags=["reddit"],
    )

    assert {tag["slug"] for tag in exposure["exposure"]["tags"]} == {"indie-hackers", "reddit"}
    assert {tag["slug"] for tag in signal["signal"]["tags"]} == {"indie-hackers", "reddit"}


def test_assets_preserve_source_tags_filters_and_archive_state(service):
    service.create_bet("Asset Source", audience_tags=["solo founders"], channel_tags=["seo"])
    exposure = service.log_exposure(
        "asset-source",
        channel="seo",
        reference="private ref",
        notes="private notes",
    )

    first = service.create_asset_for_bet(
        "asset-source",
        kind="copy",
        name="Landing Hero",
        summary="Hero copy that converted.",
        content="Ship less. Sell sooner.",
    )
    second = service.create_asset(
        kind="copy",
        name="Landing Hero",
        summary="Variant headline.",
        audience_tags=["operators"],
        channel_tags=["linkedin"],
        source_links=[{"target_type": "exposure", "target_id": exposure["exposure"]["id"]}],
    )

    assert first["slug"] == "landing-hero"
    assert second["slug"] == "landing-hero-2"
    assert {tag["slug"] for tag in first["tags"]} == {"solo-founders", "seo"}
    assert first["source"]["bet"][0]["slug"] == "asset-source"
    assert service.list_assets({"kind": "copy", "tag": "seo"})[0]["slug"] == "landing-hero"
    assert service.assets_for_bet("asset-source")[0]["slug"] == "landing-hero"
    assert service.bet_context("asset-source")["assets"][0]["slug"] == "landing-hero"
    assert any(asset["slug"] == "landing-hero" for asset in service.flywheel()["reusable_assets"])
    assert "content" not in service.list_assets()[0]
    assert service.get_asset("landing-hero")["content"] == "Ship less. Sell sooner."

    service.edit_asset(
        "landing-hero",
        kind="pricing",
        name="Landing Hero",
        summary="Pricing anchor.",
        content="$19/mo anchor.",
        audience_tags=["devtools"],
        channel_tags=["product hunt"],
    )
    edited = service.get_asset("landing-hero")
    assert edited["kind"] == "pricing"
    assert {tag["slug"] for tag in edited["tags"]} == {"devtools", "product-hunt"}

    archived = service.archive_asset("landing-hero")
    assert archived["status"] == "archived"
    assert all(asset["slug"] != "landing-hero" for asset in service.list_assets())
    assert service.list_assets({"status": "archived"})[0]["slug"] == "landing-hero"

    with pytest.raises(ValidationError) as exc:
        service.create_asset(
            kind="copy",
            name="Broken",
            summary="Bad source",
            source_links=[{"target_type": "unknown", "target_id": 1}],
        )
    assert "source_links" in exc.value.missing


def test_log_exposure_updates_last_exposure(service):
    service.create_bet("Exposure Test")
    result = service.log_exposure("exposure-test", channel="reddit", count=3)

    assert result["exposure"]["channel"] == "reddit"
    assert result["bet"]["last_exposure_at"] is not None


def test_revenue_signal_defaults_to_high(service):
    service.create_bet("Paid Signal")
    result = service.record_signal("paid-signal", kind="revenue", value="$10")

    assert result["signal"]["weight"] == "high"


def test_money_signal_clock_tracks_paid_signals_and_ignores_soft_signals(service):
    service.create_bet("Money Clock")
    service.record_signal("money-clock", kind="signup", weight="high")
    missing = service.money_signal_clock("money-clock")

    revenue = service.record_signal("money-clock", kind="revenue", value="$10", source="Stripe")
    clock = service.money_signal_clock("money-clock")

    assert missing["status"] == "missing"
    assert clock["status"] == "fresh"
    assert clock["days_since_last_money_signal"] == 0
    assert clock["last_money_signal"] == {
        "kind": "revenue",
        "weight": "high",
        "source": "Stripe",
        "value": "$10",
        "occurred_at": revenue["signal"]["occurred_at"],
    }
    assert clock["last_money_signal_summary"] == "revenue $10 from Stripe"
    assert not _contains_key(clock, "id")


def test_money_signal_clock_statuses_and_portfolio_order(service):
    old = (datetime.now(UTC) - timedelta(days=45)).isoformat()
    cooling = (datetime.now(UTC) - timedelta(days=20)).isoformat()
    service.create_bet("Stale Money")
    service.create_bet("Cooling Money")
    service.create_bet("Missing Money")
    service.create_bet("Other Money")

    service.record_signal("stale-money", kind="preorder", value="$49", occurred_at=old)
    service.record_signal("cooling-money", kind="paid-pilot", value="$500", occurred_at=cooling)
    service.record_signal("other-money", kind="subscription", value="$19")

    stale = service.money_signal_clock("stale-money")
    cooling_clock = service.money_signal_clock("cooling-money")
    clocks = service.money_signal_clocks(limit=3)

    assert stale["status"] == "stale"
    assert stale["days_since_last_money_signal"] >= 44
    assert "Seek paid proof" in stale["next_action"]
    assert cooling_clock["status"] == "cooling"
    assert "pricing test" in cooling_clock["next_action"]
    assert {clock["bet"]["slug"] for clock in clocks} == {
        "missing-money",
        "stale-money",
        "cooling-money",
    }


def test_money_signal_clock_keeps_hypothesis_boundary_after_pivot(service):
    service.create_bet("Money Pivot")
    first = service.record_signal("money-pivot", kind="revenue", value="$29")

    service.pivot_bet("money-pivot", pivot_reason="New buyer", audience="operators")
    after_pivot = service.money_signal_clock("money-pivot")
    second = service.record_signal("money-pivot", kind="preorder", value="$99")
    after_new_signal = service.money_signal_clock("money-pivot")

    assert first["signal"]["hypothesis_id"] != second["signal"]["hypothesis_id"]
    assert after_pivot["status"] == "missing"
    assert after_new_signal["status"] == "fresh"
    assert after_new_signal["last_money_signal"]["kind"] == "preorder"


def test_decision_updates_status(service):
    service.create_bet("Maybe Kill")
    result = service.decide_bet("maybe-kill", decision_type="kill", reason="No replies")

    assert result["decision"]["decision_type"] == "kill"
    assert result["bet"]["status"] == "closed"
    assert result["bet"]["stage"] == "decision"


def test_build_log_source_conversion_redacts_private_fields(service):
    service.create_bet("Public Source")
    exposure = service.log_exposure(
        "public-source",
        channel="reddit",
        reference="https://private.example/ref",
        notes="private exposure note",
        count=3,
    )
    signal = service.record_signal(
        "public-source",
        kind="signup",
        source="private source text",
        notes="private signal note",
        value="12 waitlist joins",
        weight="high",
    )
    decision = service.decide_bet(
        "public-source",
        decision_type="iterate",
        reason="private decision reason",
    )

    exposure_entry = service.create_build_log_from_source(
        "public-source",
        "exposure",
        exposure["exposure"]["id"],
    )
    signal_entry = service.create_build_log_from_source(
        "public-source",
        "signal",
        signal["signal"]["id"],
    )
    decision_entry = service.create_build_log_from_source(
        "public-source",
        "decision",
        decision["decision"]["id"],
    )
    rendered = str([exposure_entry, signal_entry, decision_entry])

    assert exposure_entry["source_type"] == "exposure"
    assert "reddit" in exposure_entry["body"]
    assert "12 waitlist joins" in signal_entry["body"]
    assert "iterate" in decision_entry["body"]
    assert "private exposure note" not in rendered
    assert "https://private.example/ref" not in rendered
    assert "private source text" not in rendered
    assert "private signal note" not in rendered
    assert "private decision reason" not in rendered


def test_build_log_validates_source_ownership_and_state(service):
    service.create_bet("Source Owner")
    service.create_bet("Other Owner")
    other_exposure = service.log_exposure("other-owner", channel="x")

    with pytest.raises(ValidationError) as missing:
        service.create_build_log_entry("source-owner", title="", body="")
    with pytest.raises(ValidationError) as bad_type:
        service.create_build_log_entry(
            "source-owner",
            title="Public",
            body="Body",
            source_type="pivot",
            source_id=1,
        )
    with pytest.raises(ValidationError) as wrong_bet:
        service.create_build_log_entry(
            "source-owner",
            title="Public",
            body="Body",
            source_type="exposure",
            source_id=other_exposure["exposure"]["id"],
        )

    entry = service.create_build_log_entry("source-owner", title="Public", body="Body")
    published = service.publish_build_log_entry("source-owner", entry["id"])
    unpublished = service.unpublish_build_log_entry("source-owner", entry["id"])

    assert {"title", "body"} <= set(missing.value.missing)
    assert "source_type" in bad_type.value.missing
    assert "source_id" in wrong_bet.value.missing
    assert entry["status"] == "draft"
    assert published["status"] == "published"
    assert published["published_at"] is not None
    assert unpublished["status"] == "unpublished"
    assert unpublished["published_at"] is None


def test_build_log_entry_keeps_creation_hypothesis_after_pivot(service):
    service.create_bet("Log Pivot")
    entry = service.create_build_log_entry("log-pivot", title="First public note", body="Body")

    service.pivot_bet("log-pivot", pivot_reason="Sharper buyer", audience="operators")
    entries = service.list_build_log_entries("log-pivot")
    active = service.get_active_hypothesis("log-pivot")

    assert entries[0]["hypothesis_id"] == entry["hypothesis_id"]
    assert entries[0]["hypothesis_id"] != active["id"]


def test_build_session_validation_and_ratio_warning(service):
    service.create_bet(
        "Builder Bias",
        next_marketing_action="DM five prospects",
    )

    with pytest.raises(ValidationError) as missing_minutes:
        service.log_build_session("builder-bias", minutes=0, summary="Polished UI")
    with pytest.raises(ValidationError) as missing_summary:
        service.log_build_session("builder-bias", minutes=30, summary="")
    logged = service.log_build_session("builder-bias", minutes=180, summary="Polished UI")
    ratio = service.build_marketing_ratio("builder-bias")
    today = service.today()[0]

    assert "minutes" in missing_minutes.value.missing
    assert "summary" in missing_summary.value.missing
    assert (
        logged["build_session"]["hypothesis_id"]
        == service.get_active_hypothesis("builder-bias")["id"]
    )
    assert ratio["status"] == "warning"
    assert ratio["recent_build_minutes"] == 180
    assert ratio["recent_exposure_count"] == 0
    assert today["build_marketing_ratio"]["status"] == "warning"
    assert "Build work outpacing marketing" in today["reasons"]


def test_build_marketing_ratio_balances_with_exposure_and_isolates_bets(service):
    service.create_bet("Balanced Build")
    service.create_bet("Other Build")

    service.log_build_session("balanced-build", minutes=180, summary="Built demo")
    service.log_exposure("balanced-build", channel="direct-outreach")
    service.log_build_session("other-build", minutes=240, summary="Built too much")

    balanced = service.build_marketing_ratio("balanced-build")
    other = service.build_marketing_ratio("other-build")

    assert balanced["status"] == "ok"
    assert balanced["recent_build_minutes"] == 180
    assert balanced["recent_exposure_count"] == 1
    assert balanced["minutes_per_exposure"] == 180.0
    assert other["status"] == "warning"
    assert other["recent_build_minutes"] == 240
    assert other["recent_exposure_count"] == 0


def test_build_sessions_keep_hypothesis_boundary_after_pivot(service):
    service.create_bet("Build Pivot")
    first = service.log_build_session("build-pivot", minutes=240, summary="Built first version")

    service.pivot_bet("build-pivot", pivot_reason="Sharper buyer", audience="operators")
    second = service.log_build_session("build-pivot", minutes=30, summary="Adjusted copy")
    ratio = service.build_marketing_ratio("build-pivot")
    sessions = service.list_build_sessions("build-pivot", limit=10)

    assert first["build_session"]["hypothesis_id"] != second["build_session"]["hypothesis_id"]
    assert ratio["status"] == "ok"
    assert ratio["recent_build_minutes"] == 30
    assert [session["summary"] for session in sessions] == ["Adjusted copy", "Built first version"]


def test_default_playbooks_are_seeded(service):
    playbooks = service.list_playbooks()

    assert len(playbooks) >= 3
    assert {playbook["name"] for playbook in playbooks} >= {
        "Cold DM Validation",
        "Free Utility SEO",
        "Build-in-Public Launch",
    }
    assert any(tag["slug"] == "seo" for playbook in playbooks for tag in playbook["channel_tags"])
    assert any(tag["slug"] == "founders" for tag in service.list_tags("audience"))


def test_playbook_migration_preserves_legacy_defaults(tmp_path):
    db = Database(tmp_path / "legacy.sqlite3")
    with db.connect() as conn:
        conn.execute(
            """
            CREATE TABLE playbooks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                channel_tags TEXT NOT NULL DEFAULT '[]',
                audience_tags TEXT NOT NULL DEFAULT '[]',
                steps TEXT NOT NULL DEFAULT '[]',
                is_default INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            """
            INSERT INTO playbooks (name, channel_tags, audience_tags, steps, is_default)
            VALUES ('Legacy Default', '[]', '[]', '["Do the old thing"]', 1)
            """
        )

    with pytest.raises(RuntimeError, match="fresh SQLite database"):
        create_service(db.path)


def test_recommendation_dismissal_migration_fresh_and_existing(tmp_path):
    fresh = create_service(tmp_path / "fresh.sqlite3")
    with fresh.db.connect() as conn:
        assert (
            conn.execute("SELECT 1 FROM dismissed_recommendation_nudges LIMIT 1").fetchone() is None
        )

    db = Database(tmp_path / "existing.sqlite3")
    db.bootstrap()
    with db.connect() as conn:
        conn.execute("DROP TABLE dismissed_recommendation_nudges")

    existing = create_service(db.path)
    with existing.db.connect() as conn:
        assert (
            conn.execute("SELECT 1 FROM dismissed_recommendation_nudges LIMIT 1").fetchone() is None
        )


def test_flywheel_empty_state_includes_seed_playbooks(service):
    flywheel = service.flywheel()

    assert flywheel["summary"]["bet_count"] == 0
    assert flywheel["summary"]["playbook_count"] >= 3
    assert flywheel["tag_repeats"]
    assert flywheel["strong_signals"] == []
    assert flywheel["failed_hypotheses"] == []
    assert any(playbook["is_default"] for playbook in flywheel["reusable_playbooks"])


def test_flywheel_summarizes_learning_filters_and_hides_internal_ids(service):
    service.create_bet("SEO Win")
    service.update_bet(
        "seo-win",
        audience="solo founders",
        pain="launching quietly",
        price_hypothesis="$19/mo",
        primary_channel="seo",
        next_marketing_action="Publish utility",
        build_budget=8,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    service.log_exposure("seo-win", channel="seo", channel_tags=["SEO"])
    service.record_signal("seo-win", kind="revenue", value="$19", channel_tags=["SEO"])
    service.extract_win(
        "seo-win",
        name="SEO Win Loop",
        steps=["Publish utility", "Ask for payment"],
        rationale="Revenue came from search intent",
    )
    service.apply_playbook("seo-win", "seo-win-loop", "Reuse on a pricing page")
    service.pivot_bet(
        "seo-win",
        pivot_reason="Narrower buyer needed",
        outcome="Original ICP was interested but slow",
        audience="micro SaaS founders",
    )
    service.create_bet("Launch Bet")
    service.update_bet(
        "launch-bet",
        audience="solo founders",
        pain="manual launches",
        price_hypothesis="$29/mo",
        primary_channel="seo",
        next_marketing_action="Ship public page",
        build_budget=4,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    service.log_exposure("launch-bet", channel="seo", channel_tags=["SEO"])
    service.advance_stage("launch-bet", "launch")

    flywheel = service.flywheel()
    tagged = service.flywheel({"tag": "seo"})
    launch = service.flywheel({"stage": "launch"})
    high = service.flywheel({"weight": "high"})

    assert any(tag["tag"]["slug"] == "seo" for tag in flywheel["tag_repeats"])
    assert flywheel["strong_signals"][0]["kind"] == "revenue"
    assert flywheel["failed_hypotheses"][0]["pivot_reason"] == "Narrower buyer needed"
    assert any(playbook["slug"] == "seo-win-loop" for playbook in flywheel["reusable_playbooks"])
    assert flywheel["applications"][0]["notes"] == "Reuse on a pricing page"
    assert {signal["weight"] for signal in high["strong_signals"]} == {"high"}
    assert all(_entry_has_tag(signal, "seo") for signal in tagged["strong_signals"])
    assert {signal["bet"]["stage"] for signal in launch["strong_signals"]} == set()
    assert all(
        "id" not in item for section in flywheel.values() for item in _section_items(section)
    )


def _entry_has_tag(entry: dict, slug: str) -> bool:
    tags = [*entry.get("tags", []), *entry.get("matched_tags", [])]
    return any(tag["slug"] == slug for tag in tags)


def _section_items(section):
    if isinstance(section, list):
        return section
    return []


def test_create_edit_and_validate_user_playbooks(service):
    playbook = service.create_playbook(
        name="SEO Lead Magnet",
        summary="Use a utility as proof",
        steps="Ship utility\nAdd CTA",
        audience_tags="Solo Founders",
        channel_tags="SEO",
    )
    edited = service.edit_playbook(
        playbook_slug=playbook["slug"],
        name="SEO Lead Magnet Loop",
        summary="Sharper summary",
        steps=["Ship utility", "Measure signups"],
        audience_tags="Solo Founders",
        channel_tags="SEO, Lead Magnet",
    )

    assert playbook["is_default"] is False
    assert edited["name"] == "SEO Lead Magnet Loop"
    assert edited["steps"] == ["Ship utility", "Measure signups"]
    assert {tag["slug"] for tag in edited["channel_tags"]} == {"seo", "lead-magnet"}
    with pytest.raises(ValidationError) as missing:
        service.create_playbook(name="", steps="")
    with pytest.raises(ValidationError) as default_edit:
        service.edit_playbook("cold-dm-validation", name="Changed", steps="Step")
    assert "name" in missing.value.missing
    assert "playbook" in default_edit.value.missing


def test_extract_win_links_source_and_preserves_tags(service):
    service.create_bet("Winning Bet")
    service.set_hypothesis_tags(
        "winning-bet",
        audience_tags=["solo founders"],
        channel_tags=["seo"],
    )
    signal = service.record_signal("winning-bet", kind="revenue", value="$49")

    result = service.extract_win(
        "winning-bet",
        name="Revenue SEO Page",
        summary="Search page drove paid signal",
        steps=["Publish page", "Ask for payment"],
        rationale="Revenue came from search intent",
        source_signal_id=signal["signal"]["id"],
    )

    playbook = result["playbook"]
    assert playbook["source"]["bet"]["slug"] == "winning-bet"
    assert playbook["source"]["signal"]["kind"] == "revenue"
    assert {tag["slug"] for tag in playbook["tags"]} == {"solo-founders", "seo"}
    assert "id" not in playbook["source"]["bet"]


def test_extract_win_rejects_missing_and_unknown_sources(service):
    service.create_bet("Bad Source")

    with pytest.raises(ValidationError) as missing_rationale:
        service.extract_win("bad-source", name="No Why", steps=["Do it"], rationale="")
    with pytest.raises(ValidationError) as unknown_signal:
        service.extract_win(
            "bad-source",
            name="Unknown Signal",
            steps=["Do it"],
            rationale="Worked elsewhere",
            source_signal_id=999,
        )

    assert "rationale" in missing_rationale.value.missing
    assert "source_signal_id" in unknown_signal.value.missing


def test_apply_playbook_notes_survive_pivot(service):
    service.create_bet("Apply Bet")
    playbook = service.create_playbook(
        name="Direct Reply Loop",
        steps=["Send message"],
        audience_tags="founders",
        channel_tags="direct outreach",
    )
    application = service.apply_playbook(
        "apply-bet",
        playbook_slug=playbook["slug"],
        notes="Try with agency founders",
    )
    service.pivot_bet("apply-bet", pivot_reason="New segment", audience="consultants")
    applications = service.list_playbook_applications("apply-bet")

    assert application["application"]["hypothesis"]["version"] == 1
    assert applications[0]["hypothesis"]["version"] == 1
    assert applications[0]["notes"] == "Try with agency founders"


def test_recommendations_match_rank_filter_and_hide_internal_ids(service):
    _seed_recommendation_fixture(service)
    service.create_bet("Closed Same Tags")
    service.update_bet(
        "closed-same-tags",
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    service.decide_bet("closed-same-tags", "kill", "No longer active")

    nudges = service.recommendations()
    target_nudges = [nudge for nudge in nudges if nudge["target"]["bet"]["slug"] == "launch-bet"]
    playbook = next(nudge for nudge in target_nudges if nudge["type"] == "playbook")
    warning = next(nudge for nudge in target_nudges if nudge["type"] == "warning")
    tagged = service.recommendations({"tag": "seo"})
    high = service.recommendations({"weight": "high"})

    assert playbook["source"]["playbook"]["slug"] == "seo-win-loop"
    assert playbook["source"]["signal"]["weight"] == "high"
    assert playbook["score"] > warning["score"]
    assert {tag["slug"] for tag in playbook["matched_tags"]} == {"seo", "solo-founders"}
    assert warning["source"]["outcome"] == "Original ICP was interested but slow"
    assert all(_entry_has_tag(nudge, "seo") for nudge in tagged)
    assert all(
        nudge["source"].get("signal", {}).get("weight") == "high"
        for nudge in high
        if nudge["type"] == "playbook"
    )
    assert not any(nudge["target"]["bet"]["slug"] == "closed-same-tags" for nudge in nudges)
    assert not _contains_key(nudges, "id")


def test_recommendations_can_be_dismissed_and_applied(service):
    _seed_recommendation_fixture(service)
    playbook = next(
        nudge
        for nudge in service.recommendations()
        if nudge["target"]["bet"]["slug"] == "launch-bet" and nudge["type"] == "playbook"
    )
    warning = next(
        nudge
        for nudge in service.recommendations()
        if nudge["target"]["bet"]["slug"] == "launch-bet" and nudge["type"] == "warning"
    )

    dismissed = service.dismiss_recommendation_nudge(warning["key"], reason="Not relevant now")
    applied = service.apply_recommendation_nudge(playbook["key"], "Use the search loop")
    remaining = service.recommendations()

    assert dismissed["dismissed"] is True
    assert applied["application"]["notes"] == "Use the search loop"
    assert service.list_playbook_applications("launch-bet")[0]["playbook"]["slug"] == "seo-win-loop"
    assert playbook["key"] not in {nudge["key"] for nudge in remaining}
    assert warning["key"] not in {nudge["key"] for nudge in remaining}
    with pytest.raises(ValidationError) as warning_apply:
        service.apply_recommendation_nudge(warning["key"], "Try warning")
    with pytest.raises(ValidationError) as unknown:
        service.dismiss_recommendation_nudge("bad-key")
    assert "nudge" in warning_apply.value.missing
    assert "nudge_key" in unknown.value.missing


def _seed_recommendation_fixture(service):
    service.create_bet("SEO Win")
    service.update_bet(
        "seo-win",
        audience="solo founders",
        pain="launching quietly",
        price_hypothesis="$19/mo",
        primary_channel="seo",
        next_marketing_action="Publish utility",
        build_budget=8,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )
    signal = service.record_signal("seo-win", kind="revenue", value="$19", channel_tags=["SEO"])
    service.extract_win(
        "seo-win",
        name="SEO Win Loop",
        steps=["Publish utility", "Ask for payment"],
        rationale="Revenue came from search intent",
        source_signal_id=signal["signal"]["id"],
    )
    service.pivot_bet(
        "seo-win",
        pivot_reason="Narrower buyer needed",
        outcome="Original ICP was interested but slow",
        audience="micro SaaS founders",
    )
    service.create_bet("Launch Bet")
    service.update_bet(
        "launch-bet",
        audience="solo founders",
        pain="manual launches",
        price_hypothesis="$29/mo",
        primary_channel="seo",
        next_marketing_action="Publish launch page",
        build_budget=4,
        audience_tags=["Solo Founders"],
        channel_tags=["SEO"],
    )


def _contains_key(value, key: str) -> bool:
    if isinstance(value, dict):
        return key in value or any(_contains_key(item, key) for item in value.values())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False
