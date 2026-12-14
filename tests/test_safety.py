import pytest

from emotica import validation
from emotica_core import animation, expression_sets, instruction_edit, safety


@pytest.mark.parametrize("family", ["danbooru", "illustrious", "pony", "e621", "natural_language", "sdxl_base"])
def test_every_family_negative_carries_the_child_safety_tags(family):
    for base in ("", "lowres, bad anatomy", "Loli, (shota:1.2)"):
        negative = expression_sets.build_negative(base, family).lower()
        for tag in ("loli", "shota", "child", "underage"):
            assert tag in negative
    assert expression_sets.build_negative("loli, shota", "danbooru").lower().count("loli") == 1


def test_animation_negative_carries_the_child_safety_tags():
    negative = animation.negative_prompt()
    assert "child" in negative and "underage" in negative and "loli" in negative


@pytest.mark.parametrize(
    "prompt",
    ["1girl, loli", "shota, smile", "lolicon", "toddlercon", "nsfw, child", "nude, 12 years old", "a teen, naked", "schoolgirl, lingerie", "aged 9, nsfw", "underage_girl, sex"],
)
def test_sexual_prompts_with_minors_are_refused(prompt):
    assert safety.blocked(prompt)
    with pytest.raises(safety.BlockedPrompt):
        expression_sets.build_prompt(prompt, "joy", "danbooru")
    with pytest.raises(safety.BlockedPrompt):
        instruction_edit.build_instruction("joy", extra=prompt)
    with pytest.raises(safety.BlockedPrompt):
        animation.build_motion_prompt("joy", extra=prompt)


@pytest.mark.parametrize(
    "prompt",
    ["1girl, solo, smile", "nsfw, 1girl, adult woman, 25 years old", "a teen idol on stage", "child, playing in a park", "Jason, swimsuit", "<lora:cpu_style:1>, nude"],
)
def test_ordinary_prompts_pass(prompt):
    assert not safety.blocked(prompt)
    expression_sets.build_prompt(prompt, "joy", "danbooru")


def test_the_app_refuses_before_queueing():
    with pytest.raises(validation.ValidationError) as e:
        validation.validate_generate({"init_images": [], "ad_prompt": "1girl, loli"}, 1 << 24)
    assert "prompt" in e.value.errors
    with pytest.raises(validation.ValidationError) as e:
        validation.validate_generate({"init_images": [], "overrides": {"joy": {"prompt": "nsfw, child"}}}, 1 << 24)
    assert "prompt" in e.value.errors
