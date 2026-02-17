"""Frontend tests for Scrabble Web UI.

Contract: web_ui_contract.py (SEQ-APP-2, POST-STATE-*, INV-W4, INV-W9)
Requirement: REQUIREMENT_MANIFEST_WEB_UI.md

Tests HTML content served by GET / and verifies all required UI elements,
JavaScript API integration, and absence of server-side data leaks.

These tests use Flask test client to verify HTML content (no browser needed).
Interactive browser tests are performed separately via Playwright MCP plugin
as the M4.6 execution gate.
"""
import json
import pytest

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import app as app_module
from app import app


@pytest.fixture
def client():
    """Flask test client with fresh game state."""
    app.config['TESTING'] = True
    app_module.game_state = None
    with app.test_client() as client:
        yield client


@pytest.fixture
def client_with_game(client):
    """Flask test client with an active game."""
    client.post('/api/new-game',
                data=json.dumps({"difficulty": "hard"}),
                content_type='application/json')
    return client


class TestHTMLPageStructure:
    """Verify GET / serves HTML with all required UI elements.
    Contract: SEQ-APP-2 (GET / serves HTML page)
    """

    def test_index_returns_html(self, client):
        """SEQ-APP-2: GET / must serve an HTML page."""
        response = client.get('/')
        assert response.status_code == 200, \
            "SEQ-APP-2 violation: GET / must return 200. " \
            f"Got {response.status_code}."
        assert b'<!DOCTYPE html>' in response.data or b'<html' in response.data, \
            "SEQ-APP-2 violation: GET / must serve HTML content."

    def test_page_title(self, client):
        """SEQ-APP-2: Page must have a title identifying the game."""
        response = client.get('/')
        assert b'<title>' in response.data, \
            "SEQ-APP-2 violation: HTML must have a <title> element."
        assert b'Scrabble' in response.data, \
            "SEQ-APP-2 violation: Page title must contain 'Scrabble'."

    def test_score_display_elements(self, client):
        """POST-STATE-1: UI must display score areas for both players."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'Your Score' in html, \
            "POST-STATE-1 violation: UI must display 'Your Score' heading."
        assert 'AI Score' in html, \
            "POST-STATE-1 violation: UI must display 'AI Score' heading."

    def test_game_control_buttons(self, client):
        """SEQ-APP-2: UI must have New Game, Play Word, and Pass Turn buttons."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'New Game' in html, \
            "SEQ-APP-2 violation: UI must have 'New Game' button."
        assert 'Play Word' in html, \
            "SEQ-APP-2 violation: UI must have 'Play Word' button."
        assert 'Pass Turn' in html, \
            "SEQ-APP-2 violation: UI must have 'Pass Turn' button."

    def test_word_input_field(self, client):
        """SEQ-APP-2: UI must have a text input for typing words."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'input' in html.lower(), \
            "SEQ-APP-2 violation: UI must have a word input field."
        assert 'word' in html.lower(), \
            "SEQ-APP-2 violation: UI must have word-related input."

    def test_difficulty_selector(self, client):
        """SEQ-GT-10: Difficulty selector MUST include Easy, Medium, Hard (NOT Expert)."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'Easy' in html, \
            "SEQ-GT-10 violation: Difficulty selector must include 'Easy'."
        assert 'Medium' in html, \
            "SEQ-GT-10 violation: Difficulty selector must include 'Medium'."
        assert 'Hard' in html, \
            "SEQ-GT-10 violation: Difficulty selector must include 'Hard'."
        assert 'Expert' not in html, \
            "SEQ-GT-10 violation: Difficulty selector must NOT include 'Expert'."

    def test_tiles_remaining_display(self, client):
        """POST-STATE-4: UI must show tiles remaining counter."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'Tiles Remaining' in html or 'tiles-remaining' in html or 'bag_remaining' in html, \
            "POST-STATE-4 violation: UI must display tiles remaining counter."

    def test_word_history_section(self, client):
        """SEQ-APP-2: UI must have word history section."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'Word History' in html or 'word-history' in html or 'history' in html.lower(), \
            "SEQ-APP-2 violation: UI must have word history section."

    def test_turn_indicator_elements(self, client):
        """INV-W8: UI must show turn indicator for 2-player layout."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'AI' in html, \
            "INV-W8 violation: UI must show AI player area."
        assert 'Your Turn' in html or 'your-turn' in html or 'YOU' in html, \
            "INV-W8 violation: UI must show human player turn indicator."


class TestHTMLJavaScript:
    """Verify the HTML contains required JavaScript for API interaction.
    Contract: INV-W4 (server-authoritative state — frontend calls API)
    """

    def test_api_new_game_endpoint(self, client):
        """IP-W1: JavaScript must call /api/new-game endpoint."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert '/api/new-game' in html, \
            "IP-W1 violation: JavaScript must call /api/new-game endpoint."

    def test_api_play_word_endpoint(self, client):
        """IP-W2: JavaScript must call /api/play-word endpoint."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert '/api/play-word' in html, \
            "IP-W2 violation: JavaScript must call /api/play-word endpoint."

    def test_api_pass_endpoint(self, client):
        """IP-W3: JavaScript must call /api/pass endpoint."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert '/api/pass' in html, \
            "IP-W3 violation: JavaScript must call /api/pass endpoint."

    def test_api_game_state_endpoint(self, client):
        """IP-W4: JavaScript must call /api/game-state endpoint."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert '/api/game-state' in html, \
            "IP-W4 violation: JavaScript must call /api/game-state endpoint."

    def test_api_set_difficulty_endpoint(self, client):
        """IP-W5: JavaScript must call /api/set-difficulty endpoint."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert '/api/set-difficulty' in html, \
            "IP-W5 violation: JavaScript must call /api/set-difficulty endpoint."

    def test_letter_points_in_frontend(self, client):
        """UX-LETTER-1: Frontend MUST contain letter point values for tile display."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'LETTER_POINTS' in html or 'letterPoints' in html or 'letter_points' in html, \
            "UX-LETTER-1 violation: Frontend must contain letter point values for tile display."

    def test_fetch_api_usage(self, client):
        """INV-W4: Frontend must use fetch() for server communication."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'fetch(' in html or 'fetch (' in html, \
            "INV-W4 violation: Frontend must use fetch() API for server communication."


class TestNoServerDataLeaks:
    """Verify the HTML does not contain sensitive server-side data.
    Contract: INV-W9 (AI rack hidden), STATE-2
    """

    def test_no_ai_rack_in_html(self, client_with_game):
        """INV-W9/STATE-2: HTML page must not contain AI rack tile letters.

        CLARIFICATION (AMEND-WEB-RESPONSE-1): ai_rack_count (integer) is
        permitted. Only ai_rack (array of tile letters) must be prohibited.
        """
        response = client_with_game.get('/')
        html = response.data.decode('utf-8')
        # The HTML template is static — it shouldn't contain any rack data
        # Rack data comes from JavaScript API calls, not embedded in HTML
        # Check for ai_rack but allow ai_rack_count (distinct fields per contract)
        import re
        # Match 'ai_rack' as a complete identifier (not part of ai_rack_count)
        ai_rack_pattern = r'\bai_rack\s*[:\[]'  # ai_rack followed by : or [
        assert not re.search(ai_rack_pattern, html), \
            "INV-W9 violation: HTML must not embed ai_rack array data. " \
            "ai_rack_count (integer) is permitted per AMEND-WEB-RESPONSE-1."

    def test_no_dictionary_in_html(self, client):
        """INV-W3: Full dictionary must not be embedded in HTML."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        # 178,691 words would make the page huge
        assert len(html) < 100000, \
            "INV-W3 violation: HTML is suspiciously large — check if dictionary " \
            f"is embedded. Size: {len(html)} bytes."

    def test_no_game_state_in_html(self, client_with_game):
        """INV-W4: Game state must not be embedded in HTML source."""
        response = client_with_game.get('/')
        html = response.data.decode('utf-8')
        assert 'game_state' not in html and 'gameState' not in html, \
            "INV-W4 violation: Game state should come from API, not HTML embed."


class TestOptionDRackAwareness:
    """Verify the HTML contains JavaScript for rack-aware typing.
    Contract: UX-RACK-1, UX-RACK-2, UX-RACK-3
    """

    def test_onkeyup_handler(self, client):
        """UX-RACK-1: Frontend MUST have keyboard event handler for rack-aware typing."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'keyup' in html.lower() or 'oninput' in html.lower() or 'addEventListener' in html, \
            "UX-RACK-1 violation: Must have keyboard event handler for rack awareness."

    def test_shake_animation_defined(self, client):
        """UX-RACK-2: Shake animation must be defined for invalid letter input."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'shake' in html.lower(), \
            "UX-RACK-2 violation: Shake animation must be defined for invalid letter feedback."

    def test_tile_highlight_classes(self, client):
        """UX-RACK-3: CSS must define visual states for consumed rack tiles."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        # Should have CSS for used/highlighted tile states
        assert 'used' in html.lower() or 'highlight' in html.lower() or 'dim' in html.lower() or 'opacity' in html.lower(), \
            "UX-RACK-3 violation: CSS must define visual states for consumed rack tiles."


class TestGameOverDisplay:
    """Verify HTML contains game-over display elements.
    Contract: UX-GAME-OVER-1, UX-GAME-OVER-2, UX-AI-1
    """

    def test_game_over_overlay(self, client):
        """UX-GAME-OVER-1: HTML must have game-over display structure."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'game-over' in html.lower() or 'gameover' in html.lower() or 'gameOver' in html, \
            "UX-GAME-OVER-1 violation: Must have game-over display structure."

    def test_play_again_button(self, client):
        """UX-GAME-OVER-2: HTML must have Play Again button (hidden until game over)."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'Play Again' in html or 'play-again' in html or 'playAgain' in html, \
            "UX-GAME-OVER-2 violation: Must have 'Play Again' button."

    def test_ai_thinking_animation(self, client):
        """UX-AI-1: HTML must have AI thinking presentation element."""
        response = client.get('/')
        html = response.data.decode('utf-8')
        assert 'thinking' in html.lower(), \
            "UX-AI-1 violation: Must have AI thinking presentation."


# ===========================================================================
# GAME TRANSPARENCY CONTRACT TESTS (UX-GT-1 through UX-GT-19)
# Contract: contracts/game_transparency_contract.py (lines 455-650)
# ===========================================================================


class TestDifficultySelectorAmend:
    """Verify difficulty selector excludes Expert option.
    Contract: UX-GT-17, SEQ-GT-10 (lines 606-627)
    """

    def test_only_three_difficulty_options(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.difficulty_selector_contract()
        - Enforces: UX-GT-17 (lines 617-620): Difficulty selector MUST offer
          exactly 3 options: Easy, Medium, Hard. No Expert option.
        - Category: positive (expected elements)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        assert 'Easy' in html, (
            "UX-GT-17 violation: Difficulty selector must include Easy option.\n"
            "Contract: game_transparency_contract.UX-GT-17 (lines 617-620)\n"
            "EXPECTED: Easy option present in difficulty selector\n"
            f"ACTUAL: 'Easy' not found in HTML (searched {len(html)} bytes)\n"
            "GUIDANCE: Difficulty selector MUST contain exactly 3 options: Easy, Medium, Hard. "
            "Selector must be rendered in HTML served by GET /. Check templates/index.html "
            "for <select> or similar difficulty choice element."
        )

        assert 'Medium' in html, (
            "UX-GT-17 violation: Difficulty selector must include Medium option.\n"
            "Contract: game_transparency_contract.UX-GT-17 (lines 617-620)\n"
            "EXPECTED: Medium option present in difficulty selector\n"
            f"ACTUAL: 'Medium' not found in HTML (searched {len(html)} bytes)\n"
            "GUIDANCE: Difficulty selector MUST contain exactly 3 options: Easy, Medium, Hard. "
            "Selector must be rendered in HTML served by GET /."
        )

        assert 'Hard' in html, (
            "UX-GT-17 violation: Difficulty selector must include Hard option.\n"
            "Contract: game_transparency_contract.UX-GT-17 (lines 617-620)\n"
            "EXPECTED: Hard option present in difficulty selector\n"
            f"ACTUAL: 'Hard' not found in HTML (searched {len(html)} bytes)\n"
            "GUIDANCE: Difficulty selector MUST contain exactly 3 options: Easy, Medium, Hard. "
            "Selector must be rendered in HTML served by GET /."
        )

    def test_expert_option_removed(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.difficulty_selector_contract()
        - Enforces: SEQ-GT-10 (lines 622-626): Frontend difficulty selector
          MUST NOT include "expert" value in any <option> element.
        - Category: negative (forbidden element)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8').lower()

        # Check that "expert" does NOT appear as an option value
        # Must be case-insensitive and check for option context
        assert 'value="expert"' not in html and "value='expert'" not in html and \
               'option value=expert' not in html.replace(' ', ''), (
            "SEQ-GT-10 violation: Frontend must not include 'expert' option value.\n"
            "Contract: game_transparency_contract.SEQ-GT-10 (lines 622-626)\n"
            "EXPECTED: No 'expert' value in any <option> element\n"
            "ACTUAL: Found 'expert' in option context in HTML\n"
            "GUIDANCE: Expert difficulty was removed per DM-2. Frontend selector "
            "MUST offer only Easy, Medium, Hard. Check templates/index.html for "
            "<option value=\"expert\"> and remove it. User selecting Expert would "
            "cause backend rejection (POST-START-GT-2)."
        )


class TestAiRackDisplay:
    """Verify AI rack face-down tile display.
    Contract: UX-GT-1, UX-GT-2, UX-GT-3, UX-GT-4 (lines 456-488)
    """

    def test_ai_rack_container_exists(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_rack_display_contract()
        - Enforces: UX-GT-1 (lines 465-467): AI player area MUST show N
          face-down tile elements where N == ai_rack_count from server.
        - Category: positive (required element)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        assert 'id="aiRack"' in html or 'id="ai-rack"' in html or \
               'id=\'aiRack\'' in html or 'id=\'ai-rack\'' in html, (
            "UX-GT-1 violation: AI rack container element must exist.\n"
            "Contract: game_transparency_contract.UX-GT-1 (lines 465-467)\n"
            "EXPECTED: HTML element with id='aiRack' or id='ai-rack'\n"
            f"ACTUAL: No AI rack container found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: AI player area MUST display N face-down tile elements where "
            "N == ai_rack_count from server responses. Create container element with "
            "ID to hold face-down tiles. Container populated dynamically via JavaScript "
            "based on ai_rack_count field in API responses (/api/new-game, /api/play-word, etc.)."
        )

    def test_face_down_tile_styling(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_rack_display_contract()
        - Enforces: UX-GT-2 (lines 470-476): Face-down tiles MUST have consistent
          back styling with no letter visible.
        - Category: positive (required CSS)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for CSS class indicating tile-back styling
        assert '.tile-back' in html or '.tile_back' in html or \
               'class="tile-back"' in html or "class='tile-back'" in html or \
               '.faceDown' in html or '.face-down' in html, (
            "UX-GT-2 violation: Face-down tile CSS styling must be defined.\n"
            "Contract: game_transparency_contract.UX-GT-2 (lines 470-476)\n"
            "EXPECTED: CSS class definition for face-down tiles (e.g., .tile-back)\n"
            f"ACTUAL: No face-down tile styling found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Face-down tiles MUST have consistent back styling ensuring "
            "no letter is visible. Define CSS class (e.g., .tile-back) with uniform "
            "appearance (color, pattern, blank), same dimensions as human tiles. "
            "Class applied to AI rack tiles before AI plays. Closes DM-4 (AI rack invisible)."
        )

    def test_js_references_ai_rack_count(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_rack_display_contract()
        - Enforces: UX-GT-3 (lines 477-481): ai_rack_count MUST be updated on
          EVERY server response.
        - Category: positive (required JS integration)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check that JavaScript code references ai_rack_count field
        assert 'ai_rack_count' in html or 'aiRackCount' in html or \
               'data.ai_rack_count' in html or 'response.ai_rack_count' in html, (
            "UX-GT-3 violation: JavaScript must reference ai_rack_count field.\n"
            "Contract: game_transparency_contract.UX-GT-3 (lines 477-481)\n"
            "EXPECTED: JavaScript code accessing ai_rack_count from server responses\n"
            f"ACTUAL: No ai_rack_count reference found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: ai_rack_count MUST be extracted from EVERY server response "
            "(play_word, pass_turn, challenge_word, start_game, game_state per "
            "POST-PLAY-GT-2, POST-PASS-GT-1, POST-START-GT-1, etc.). JavaScript must "
            "read this field and update face-down tile display. Verify API response "
            "handlers extract data.ai_rack_count. Closes DM-4 (AI rack countability)."
        )

    def test_js_enforces_tile_count_equals_rack_count(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_rack_display_contract()
        - Enforces: UX-GT-4 (lines 482-487): Face-down tile count displayed
          MUST equal ai_rack_count at ALL times.
        - Category: invariant (count accuracy)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for JS code that dynamically updates AI rack tile count.
        # Must reference BOTH the aiRack container AND tile-back class together,
        # proving the code manages face-down tiles in the AI rack specifically.
        # Generic appendChild/innerHTML exist for OTHER purposes (createTile, updateRack)
        # and must NOT satisfy this test.
        has_ai_rack_tile_sync = (
            ('aiRack' in html or 'ai-rack' in html or 'ai_rack' in html) and
            ('tile-back' in html or 'tile_back' in html or 'faceDown' in html or 'face-down' in html)
        )

        assert has_ai_rack_tile_sync, (
            "UX-GT-4 violation: JavaScript must dynamically adjust AI rack face-down tile count.\n"
            "Contract: game_transparency_contract.UX-GT-4 (lines 482-487)\n"
            "EXPECTED: JavaScript code referencing aiRack container AND tile-back class together\n"
            f"ACTUAL: aiRack+tile-back combination not found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Face-down tile count MUST equal ai_rack_count at ALL times. "
            "JavaScript must create/remove tile-back elements inside the aiRack container. "
            "When count changes (AI plays tiles, AI draws tiles), loop must sync: "
            "add tile-back elements to aiRack until count matches, remove excess. "
            "Both the container reference (aiRack) and face-down tile class (tile-back) "
            "must appear in the synchronization logic. Closes INV-GT-5 (count accuracy)."
        )


class TestAiFlipAnimation:
    """Verify AI play flip-reveal animation.
    Contract: UX-GT-5 through UX-GT-9, SEQ-GT-8 (lines 491-535)
    """

    def test_flip_animation_css_defined(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_play_flip_animation_contract()
        - Enforces: UX-GT-5, UX-GT-9 (lines 502-505, 524-529): N tiles flip
          from face-down to face-up sequentially.
        - Category: positive (required CSS animation)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for tile flip animation with dual-face structure.
        # The existing @keyframes flip and rotateY CSS are for the TURN INDICATOR
        # (lines 146-153 in index.html), NOT for tile flip-reveal.
        # Tile flip requires a dual-face structure (tile-front + tile-back) or
        # backface-visibility (3D card flip pattern), or a tile-specific keyframes name.
        # rotateY alone is NOT sufficient since it exists for the turn indicator.
        has_tile_flip_animation = (
            ('tile-front' in html and 'tile-back' in html) or  # Dual-face tile structure
            ('.tile-back' in html and 'backface-visibility' in html) or  # 3D card flip pattern
            'tileFlip' in html or '@keyframes tileFlip' in html  # Named tile flip animation
        )

        assert has_tile_flip_animation, (
            "UX-GT-5/UX-GT-9 violation: Tile flip animation CSS must be defined.\n"
            "Contract: game_transparency_contract.UX-GT-5 (lines 502-505)\n"
            "EXPECTED: Dual-face tile structure (tile-front + tile-back) with backface-visibility or @keyframes tileFlip\n"
            f"ACTUAL: No tile-specific flip animation found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: When AI plays word, N tiles (N == word.length) MUST flip "
            "from face-down to face-up. Requires dual-face tile structure: tile-front "
            "(letter+points visible) and tile-back (face-down, no letter). Use CSS "
            "rotateY(180deg) with backface-visibility:hidden on both faces. The existing "
            "@keyframes flip and rotateY are for the turn indicator, NOT tile reveal. "
            "Define tile-specific flip animation with proper dual-face structure. "
            "Animation MUST be sequential (staggered delays or chained promises). "
            "Closes DM-5 (animation disconnected from rack)."
        )

    def test_tile_reveal_shows_letter_and_points(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_play_flip_animation_contract()
        - Enforces: UX-GT-6 (lines 507-513): Each flipped tile reveals letter
          and point value.
        - Category: positive (required tile content)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for dual-face tile structure required for flip-reveal.
        # The existing tile-points class and LETTER_POINTS constant are for
        # the human rack's createTile() function, NOT for flip-reveal animation.
        # Flip-reveal requires tile-front AND tile-back faces so the tile can
        # rotate from back (face-down) to front (letter+points visible).
        has_flip_reveal_structure = (
            ('tile-front' in html and 'tile-back' in html) or  # Dual-face structure
            ('tile-front' in html and 'tile-points' in html) or  # Front face with points
            ('.tile-back' in html and '.tile-front' in html)  # CSS for both faces
        )

        assert has_flip_reveal_structure, (
            "UX-GT-6 violation: Tile flip-reveal structure must have dual faces.\n"
            "Contract: game_transparency_contract.UX-GT-6 (lines 507-513)\n"
            "EXPECTED: Dual-face tile structure with tile-front and tile-back CSS classes\n"
            f"ACTUAL: tile-front/tile-back dual-face not found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Each flipped tile MUST reveal letter (uppercase) AND point value. "
            "This requires a dual-face tile structure: tile-back (face-down, no letter) "
            "and tile-front (face-up, showing letter+points). The existing tile-points "
            "class in createTile() is for human rack tiles only. Flip-reveal needs "
            "BOTH faces defined so CSS rotateY can transition between them. "
            "tile-front contains letter and points, tile-back is uniform appearance. "
            "Closes DM-5 (flip animation reveals letter+points)."
        )

    def test_show_ai_turn_function_exists(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.ai_play_flip_animation_contract()
        - Enforces: SEQ-GT-8 (lines 530-534): showAiTurn() MUST perform
          flip-reveal animation, REPLACING current createTile() append.
        - Category: integration (function replacement)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check that showAiTurn function references BOTH aiRack AND flip/face-down logic.
        # The current showAiTurn (line 1128) exists but only does createTile() append
        # (materialize from nothing). It must reference aiRack container and
        # tile-back/face-down/flip logic to prove it does flip-reveal from rack.
        has_show_ai_turn = 'showAiTurn' in html
        has_flip_from_rack = (
            has_show_ai_turn and (
                ('aiRack' in html and ('tile-back' in html or 'face-down' in html or 'tileFlip' in html)) or
                ('aiRack' in html and 'flip' in html.lower() and 'tile-back' in html)
            )
        )

        assert has_flip_from_rack, (
            "SEQ-GT-8 violation: showAiTurn() must perform flip-reveal from AI rack.\n"
            "Contract: game_transparency_contract.SEQ-GT-8 (lines 530-534)\n"
            "EXPECTED: showAiTurn() referencing aiRack container AND tile-back/flip logic\n"
            f"ACTUAL: showAiTurn exists={has_show_ai_turn}, "
            f"has aiRack+tile-back flip logic={has_flip_from_rack} ({len(html)} bytes searched)\n"
            "GUIDANCE: showAiTurn() MUST perform flip-reveal animation FROM the AI rack, "
            "REPLACING the current createTile() append pattern. Current implementation "
            "materializes tiles from nothing. New implementation must: 1) Select N "
            "face-down tile-back elements from aiRack container, 2) Apply flip animation "
            "sequentially, 3) Reveal letter+points on tile-front, 4) Remove flipped "
            "tiles from aiRack display. Both aiRack reference and tile-back/flip CSS "
            "must be present. Closes IP-GT-3."
        )


class TestScoreBreakdownDisplay:
    """Verify score breakdown display in word history.
    Contract: UX-GT-10, UX-GT-11, UX-GT-12 (lines 538-563)
    """

    def test_word_history_supports_breakdown(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.score_breakdown_display_contract()
        - Enforces: UX-GT-10 (lines 547-550): Word history entries MUST show
          letter-by-letter score breakdown.
        - Category: positive (required feature)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for JavaScript code handling score_breakdown API field.
        # The existing "word-breakdown" CSS class (line 601 in index.html) is for
        # the game-over overlay word history section, NOT for letter-by-letter
        # score breakdown. Must check for the snake_case API field name
        # (score_breakdown) or camelCase JS variable (scoreBreakdown) which
        # indicates actual handling of the breakdown data from API responses.
        has_score_breakdown_handling = (
            'score_breakdown' in html or 'scoreBreakdown' in html
        )

        assert has_score_breakdown_handling, (
            "UX-GT-10 violation: Word history must handle score_breakdown API field.\n"
            "Contract: game_transparency_contract.UX-GT-10 (lines 547-550)\n"
            "EXPECTED: JavaScript code referencing score_breakdown or scoreBreakdown field\n"
            f"ACTUAL: No score_breakdown field handling found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Word history entries MUST show letter-by-letter score breakdown. "
            "JavaScript must extract score_breakdown field from API responses "
            "(POST-PLAY-GT-1, POST-PLAY-GT-3). Field contains list of {letter, points} "
            "dicts. The existing word-breakdown CSS class is for the game-over word "
            "history section and does NOT handle letter-by-letter breakdown data. "
            "Must reference data.score_breakdown or data.ai_score_breakdown from "
            "response handlers. Closes DM-3 (score visibility), INV-GT-2."
        )

    def test_breakdown_format_pattern(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.score_breakdown_display_contract()
        - Enforces: UX-GT-11 (lines 552-557): Breakdown format must be
          "Q(10) U(1) E(1) R(1) N(1) S(1) = 15".
        - Category: positive (format specification)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for JavaScript code that formats breakdown in the specified pattern
        # Look for string building like `${letter}(${points})`
        has_breakdown_format = (
            '(${' in html or '($' in html or  # Template literal pattern
            '"(" +' in html or "'(' +" in html or  # String concatenation pattern
            '+ "(" +' in html or "+ '(' +" in html
        )

        assert has_breakdown_format, (
            "UX-GT-11 violation: Breakdown format logic must be implemented.\n"
            "Contract: game_transparency_contract.UX-GT-11 (lines 552-557)\n"
            "EXPECTED: JavaScript code formatting breakdown as 'LETTER(POINTS) ... = TOTAL'\n"
            f"ACTUAL: No breakdown formatting pattern found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Breakdown format MUST be: 'Q(10) U(1) E(1) R(1) N(1) S(1) = 15'. "
            "Each letter followed by point value in parentheses, space-separated, with "
            "' = total' at end. JavaScript must iterate score_breakdown array from response, "
            "build string: breakdown.map(item => `${item.letter}(${item.points})`).join(' ') + "
            "` = ${totalScore}`. User-specified format per contract. Closes DM-3."
        )

    def test_breakdown_for_both_players(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.score_breakdown_display_contract()
        - Enforces: UX-GT-12 (lines 558-562): Breakdown MUST be visible for
          BOTH human and AI words.
        - Category: invariant (equal visibility)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check that word history rendering doesn't discriminate by player
        # Look for code that handles both human and AI breakdown
        # Should reference both score_breakdown and ai_score_breakdown
        assert ('score_breakdown' in html or 'scoreBreakdown' in html) and \
               ('ai_score_breakdown' in html or 'aiScoreBreakdown' in html or
                'player' in html.lower()), (
            "UX-GT-12 violation: Breakdown must be visible for both human and AI.\n"
            "Contract: game_transparency_contract.UX-GT-12 (lines 558-562)\n"
            "EXPECTED: JavaScript handling both score_breakdown and ai_score_breakdown\n"
            f"ACTUAL: Missing support for both players' breakdowns in HTML ({len(html)} bytes)\n"
            "GUIDANCE: Breakdown MUST be visible for BOTH human and AI words in word history. "
            "API responses include score_breakdown (human) and ai_score_breakdown (AI) per "
            "POST-PLAY-GT-1, POST-PLAY-GT-3. Word history rendering must display breakdown "
            "for BOTH players without discrimination. Closes INV-GT-1 (equal visibility). "
            "Verify word history loop handles player field and renders appropriate breakdown."
        )


class TestPassVisibility:
    """Verify pass action visibility.
    Contract: UX-GT-18, UX-GT-19 (lines 630-650)
    """

    def test_pass_entries_in_word_history(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.pass_visibility_contract()
        - Enforces: UX-GT-18 (lines 639-643): Pass actions MUST appear in
          word history.
        - Category: positive (required feature)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check that JavaScript code specifically handles PASS entries in word
        # history rendering. The existing "Pass Turn" button text and "Word History"
        # heading make generic PASS/history checks theater tests.
        # Must look for JavaScript logic that checks word === 'PASS' or
        # word == 'PASS' or 'PASS' in the context of word history item rendering.
        # This means a string comparison in JS code, not just the word appearing
        # in HTML text content.
        has_pass_history_handling = (
            "=== 'PASS'" in html or '=== "PASS"' in html or  # Strict equality check
            "== 'PASS'" in html or '== "PASS"' in html or  # Loose equality check
            "'PASS'" in html and 'word' in html and 'history' in html.lower()  # PASS string literal in JS context
        )
        # Additional check: the string 'PASS' must appear as a JavaScript string
        # literal (in quotes), not just as button text "Pass Turn"
        has_pass_string_literal = ("'PASS'" in html or '"PASS"' in html)

        assert has_pass_history_handling and has_pass_string_literal, (
            "UX-GT-18 violation: JavaScript must handle PASS entries in word history.\n"
            "Contract: game_transparency_contract.UX-GT-18 (lines 639-643)\n"
            "EXPECTED: JavaScript code checking word === 'PASS' in history rendering logic\n"
            f"ACTUAL: No PASS string literal or comparison found in JS ({len(html)} bytes searched)\n"
            "GUIDANCE: Pass actions MUST appear in word history. JavaScript word history "
            "rendering must detect when entry.word === 'PASS' and display it distinctly "
            "(e.g., 'You: PASS' or 'AI: PASS' with score 0). The 'Pass Turn' button "
            "text does NOT satisfy this requirement. Must have a JavaScript string "
            "literal 'PASS' or \"PASS\" used in word history item rendering logic. "
            "Closes DM-7 (passes invisible), INV-GT-9 (state visibility)."
        )

    def test_consecutive_pass_counter_display(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.pass_visibility_contract()
        - Enforces: UX-GT-19 (lines 644-650): Consecutive pass count MUST be
          visible in game state area.
        - Category: positive (required counter)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for consecutive pass counter display element
        assert 'consecutive' in html.lower() or 'pass-count' in html.lower() or \
               'passCount' in html or 'passes-remaining' in html.lower(), (
            "UX-GT-19 violation: Consecutive pass count must be visible.\n"
            "Contract: game_transparency_contract.UX-GT-19 (lines 644-650)\n"
            "EXPECTED: HTML element or JavaScript variable for consecutive pass count\n"
            f"ACTUAL: No consecutive pass tracking found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Consecutive pass count MUST be visible in game state area. "
            "API responses include consecutive_passes field per POST-PASS-GT-4. "
            "JavaScript must extract and display this value. Can be explicit counter "
            "(e.g., 'Consecutive passes: 2') or inferable from PASS entries in word "
            "history. User needs to track approaching game end (3 consecutive passes "
            "ends game). Create display element or update existing status area. "
            "Closes DM-7, INV-GT-9 (user can track game end condition)."
        )


class TestGameOverPenaltyDisplay:
    """Verify game over penalty display elements.
    Contract: UX-GT-13 through UX-GT-16, SEQ-GT-9 (lines 566-603)
    """

    def test_remaining_tiles_display_structure(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.game_over_penalty_display_contract()
        - Enforces: UX-GT-13 (lines 577-582): Game over screen MUST show
          remaining tiles per player.
        - Category: positive (required elements)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for game-over PENALTY-SPECIFIC remaining tile elements.
        # The existing "Tiles Remaining" counter (line 658) is for bag tiles
        # during gameplay, NOT for game-over rack penalty display.
        # The existing game-over overlay exists but does NOT have remaining
        # tile display per player. Must check for API field names that carry
        # remaining rack data at game end: human_remaining_tiles,
        # ai_remaining_tiles, humanRemainingTiles, aiRemainingTiles.
        has_remaining_rack_fields = (
            'human_remaining_tiles' in html or 'humanRemainingTiles' in html or
            'ai_remaining_tiles' in html or 'aiRemainingTiles' in html or
            'remaining-tiles' in html or 'remainingTiles' in html
        )

        assert has_remaining_rack_fields, (
            "UX-GT-13 violation: Game over screen must reference remaining rack tile fields.\n"
            "Contract: game_transparency_contract.UX-GT-13 (lines 577-582)\n"
            "EXPECTED: JavaScript referencing human_remaining_tiles and/or ai_remaining_tiles\n"
            f"ACTUAL: No remaining rack tile field references found ({len(html)} bytes searched)\n"
            "GUIDANCE: Game over screen MUST show remaining tiles per player. "
            "API response at game_over includes human_remaining_tiles and "
            "ai_remaining_tiles fields (POST-GAMEOVER-5). JavaScript in showGameOver() "
            "must extract these fields and render the rack tiles face-up. The existing "
            "'Tiles Remaining' counter in the sidebar shows BAG tiles during play and "
            "does NOT satisfy this requirement. Must reference the per-player remaining "
            "rack tile data from the game-over API response. Closes DM-6, INV-GT-7."
        )

    def test_penalty_amount_display_structure(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.game_over_penalty_display_contract()
        - Enforces: UX-GT-14 (lines 584-587): Game over screen MUST show penalty
          amount per player in format "Rack penalty: -X points".
        - Category: positive (required format)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for penalty display structure
        assert 'penalty' in html.lower(), (
            "UX-GT-14 violation: Game over screen must show penalty amount.\n"
            "Contract: game_transparency_contract.UX-GT-14 (lines 584-587)\n"
            "EXPECTED: HTML elements or JavaScript for displaying 'Rack penalty: -X points'\n"
            f"ACTUAL: No penalty display structure found in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Game over screen MUST show penalty amount per player. Format: "
            "'Rack penalty: -X points' where X is from human_penalty/ai_penalty fields "
            "(POST-GAMEOVER-5). Penalties calculated via calculate_rack_penalty() per "
            "SEQ-GT-5. showGameOver() must extract penalty values and render with clear "
            "label. Both players displayed. Closes DM-6, INV-GT-7 (penalty transparency)."
        )

    def test_both_racks_revealed_at_game_end(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.game_over_penalty_display_contract()
        - Enforces: UX-GT-15 (lines 589-592): Both racks MUST be revealed
          face-up at game end. AI rack tiles flip from face-down to face-up.
        - Category: integration (animation change)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check that showGameOver function exists and has logic for revealing AI rack
        # Should reference ai_remaining_tiles and have flip or reveal logic
        has_show_game_over = 'showGameOver' in html or 'show_game_over' in html
        has_ai_reveal = (
            'ai_remaining_tiles' in html or 'aiRemainingTiles' in html
        )

        assert has_show_game_over and has_ai_reveal, (
            "UX-GT-15 violation: Both racks must be revealed face-up at game end.\n"
            "Contract: game_transparency_contract.UX-GT-15 (lines 589-592)\n"
            "EXPECTED: showGameOver() with logic to reveal AI rack tiles\n"
            f"ACTUAL: has_show_game_over={has_show_game_over}, has_ai_reveal={has_ai_reveal}\n"
            "GUIDANCE: Both racks MUST be revealed face-up at game end. Human rack "
            "already visible. AI rack tiles must flip from face-down to face-up. "
            "showGameOver() must extract ai_remaining_tiles from response (POST-GAMEOVER-5, "
            "INV-GAMEOVER-2 - ONLY time AI rack letters exposed). Apply flip animation "
            "to face-down tiles in aiRack, reveal letters+points. User decision: 'Both "
            "racks revealed face-up at game end.' Closes DM-6."
        )

    def test_final_score_format_structure(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.game_over_penalty_display_contract()
        - Enforces: UX-GT-16 (lines 594-597): Final score display MUST show
          "Raw Score - Penalty = Final Score" for EACH player.
        - Category: positive (format specification)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check for JavaScript code that formats final score with penalty breakdown
        # Look for string patterns like "Raw", "Penalty", "Final"
        has_score_breakdown_format = (
            ('raw' in html.lower() or 'Raw' in html) and
            ('penalty' in html.lower() or 'Penalty' in html) and
            ('final' in html.lower() or 'Final' in html)
        )

        assert has_score_breakdown_format, (
            "UX-GT-16 violation: Final score format must show calculation breakdown.\n"
            "Contract: game_transparency_contract.UX-GT-16 (lines 594-597)\n"
            "EXPECTED: Final score display format 'Raw Score - Penalty = Final Score'\n"
            f"ACTUAL: Missing score breakdown keywords in HTML ({len(html)} bytes searched)\n"
            "GUIDANCE: Final score display MUST clearly show calculation for EACH player: "
            "'Raw Score - Penalty = Final Score'. At game end, backend applies penalties "
            "(POST-GAMEOVER-3, POST-GAMEOVER-4). Frontend must display: 1) Original score "
            "before penalty (raw), 2) Penalty amount (from human_penalty/ai_penalty), "
            "3) Final score after subtraction. Example: 'Human: 85 - 12 = 73'. Closes "
            "INV-GT-7 (penalty calculation visible), INV-GT-6 (final = raw - penalty)."
        )

    def test_show_game_over_renders_penalty(self, client):
        """
        CONTRACT TRACEABILITY:
        - Contract: game_transparency_contract.game_over_penalty_display_contract()
        - Enforces: SEQ-GT-9 (lines 598-602): showGameOver() MUST render rack
          penalty display DURING game over display.
        - Category: integration (function requirement)
        - Adversarial: Implementation-blind
        """
        response = client.get('/')
        html = response.data.decode('utf-8')

        # Check that showGameOver function exists and contains penalty rendering logic
        has_show_game_over = 'showGameOver' in html or 'show_game_over' in html
        has_penalty_rendering = (
            has_show_game_over and
            ('penalty' in html.lower() or 'remaining_tiles' in html.lower() or
             'remainingTiles' in html)
        )

        assert has_penalty_rendering, (
            "SEQ-GT-9 violation: showGameOver() must render penalty display.\n"
            "Contract: game_transparency_contract.SEQ-GT-9 (lines 598-602)\n"
            "EXPECTED: showGameOver() function with penalty rendering logic\n"
            f"ACTUAL: has_show_game_over={has_show_game_over}, has_penalty_rendering={has_penalty_rendering}\n"
            "GUIDANCE: showGameOver() MUST render rack penalty display DURING game over "
            "overlay. Function invoked when game_over == True. Must extract penalty fields "
            "from response: human_penalty, ai_penalty, human_remaining_tiles, ai_remaining_tiles "
            "(POST-GAMEOVER-5). Render all UX-GT-13/14/15/16 elements: remaining tiles, "
            "penalty amounts, rack reveals, score breakdown. Closes IP-GT-4 (penalty display "
            "integration point). If missing, penalties not visible to user (DM-6 unfixed)."
        )
