import pytest
from pydantic import ValidationError
from app.api.v1.me import ProfilePatch

def test_profile_patch_rejects_role_escalation() -> None:
    with pytest.raises(ValidationError):
        ProfilePatch(role="admin")

def test_profile_patch_validates_band_and_nickname() -> None:
    with pytest.raises(ValidationError):
        ProfilePatch(target_band=9.5)
    with pytest.raises(ValidationError):
        ProfilePatch(nickname="")

def test_profile_patch_accepts_supported_fields() -> None:
    payload = ProfilePatch(nickname="新昵称", target_exam="toefl", target_band=5.0)
    assert payload.target_exam == "toefl"
    assert payload.target_band == 5.0
