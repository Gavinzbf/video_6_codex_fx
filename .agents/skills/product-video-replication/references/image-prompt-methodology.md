# Image Prompt Methodology For Video Replication

Use this reference whenever generating scene anchors, person anchors, product reference images, or first-frame references for a 1:1 video remake.

## Core Idea

Image-generation prompts should read like instructions to a visual designer, not a pile of style keywords. Always define:

- the visual task,
- the use case,
- each reference image's role,
- what must stay locked,
- what must be changed,
- composition and crop,
- lighting/material/style,
- output specs,
- forbidden artifacts.

## Prompt Formula

```text
Task type + use case + reference image roles + subject lock + scene/action + composition/crop + lighting/material + text handling + style + output specs + constraints
```

For video replication first frames, `composition/crop` is mandatory. A first frame that has the right person and scene but the wrong framing is a failed reference.

## Recommended Structure

```text
Create / Recreate a [image type] for [video-generation first frame].

Use the uploaded images with these roles:
Image 1: [role].
Image 2: [role].
Image 3: [role].

Subject:
[identity, product, wardrobe, body/scale, required action]

Scene:
[environment, background continuity, lighting, mood]

Composition:
[aspect ratio, camera distance, camera height, shot size, crop boundary, subject position, subject scale, negative space, source-frame matching notes]

Style:
[UGC phone video, realistic photography, commercial product photo, etc.]

Output:
[ratio, 1K by default, pure image, no text/no UI/no watermark]

Constraints:
[what not to copy, what not to change, what not to invent]
```

## Reference Image Roles

Never write only "use these references." Assign a job to each reference:

- Product identity reference: preserve product shape, color, material, logo, packaging text, structure, and real-world scale.
- Person identity reference: preserve face shape, hairstyle, age, body proportion, wardrobe logic, and temperament.
- Scene anchor reference: preserve the location layout, wall/floor/ceiling materials, fixture positions, lighting direction, and major background objects.
- Composition reference: preserve only framing, subject scale, crop boundary, camera angle, subject placement, and visual rhythm. Do not copy the original person, original brand, original text, watermark, platform UI, or exact copyrighted background.
- Style reference: preserve only light quality, color grade, atmosphere, lens feel, and texture.
- Continuity master image: an approved generated in-scene image used as the primary base/reference for the next related pose, outfit, expression, or before/after transformation. Preserve the generated person's identity, the generated room, camera position, lighting, and body proportions unless the new shot explicitly changes one of them.

## Default Output Setting

Use `1K` as the default requested output size/quality for generated images unless the user, provider, or downstream platform requires a different setting. Record that requested setting in the local manifest and image-generation log.

## Continuity Master Strategy

When the first image in a repeated-person/repeated-scene set passes review, promote it to a continuity master for the next related image.

- For a simple pose, gesture, expression, or outfit change, use the approved generated image directly as the primary reference or edit base.
- For before/after videos, the approved "before" frame is often the best base for the "after" frame. Keep the same face, body, camera position, scene layout, lighting, and background; change only the planned wardrobe, posture, styling, expression, or product interaction.
- Keep the source frame as a composition-only reference for the new shot, but explicitly state that it must not influence face identity, body identity, hair, skin, or generated-scene background.
- Do not keep returning to a four-view person anchor as the primary identity reference when the approved in-scene image already shows the person well. The four-view anchor becomes a fallback for missing angles or identity repair.
- Use the full reference stack again when the new shot replaces most visible content, changes product category, changes the whole outfit system, changes the scene, or needs an angle/identity detail not present in the continuity master.

## Composition Lock For 1:1 Video Remakes

Before generating first frames, create a composition record for each visual shot or continuity group:

- shot size: close-up, medium close-up, medium shot, knee-up, full body, product close-up,
- body crop: forehead/head/top hair, chest, waist, hip, mid-thigh, knee, shin, shoes,
- subject scale: approximate percentage of frame height and width occupied by the main subject,
- subject placement: center, left third, right third, profile direction, gaze direction,
- camera height: low phone angle, chest height, mirror height, tabletop close-up,
- background visibility: how much ceiling/floor/side wall is visible,
- negative space: where empty space exists and whether it is important,
- overlay safe area: if source text exists, reserve similar empty space but do not render text in the reference image unless explicitly requested.

For 1:1 replication, match the source frame's visual structure even when changing identity, background, or product. The remake should be original in identity but similar in composition.

## Mandatory Composition Rules

- If the source frame is knee-up, do not generate a full-body frame.
- If the source frame crops out the shoes, do not show shoes.
- If the source character fills most of the frame, do not generate a distant small subject with lots of empty room.
- If the source is a tight product close-up, do not generate a wide lifestyle shot.
- Match camera distance before fine-tuning background details.
- Match crop boundary before wardrobe/accessory details.
- Use a source frame as composition reference when needed, but explicitly restrict it to layout/camera/framing only.

## First-Frame Prompt Checklist

Before sending a prompt:

- Did I define the role of every reference image?
- Did I include exact crop boundaries?
- Did I include approximate subject scale?
- Did I say whether feet/shoes are visible?
- Did I say how much ceiling and floor should be visible?
- Did I separate composition reference from identity/background reference?
- If this is a later image in the same scene, did I use the approved generated image as the continuity master instead of over-relying on the four-view anchor?
- Did I forbid copying source identity, text, watermark, UI, and brand elements?

## Self-Review Checklist

Review generated first frames side by side with the source composition frame:

- Same shot size?
- Same body crop boundary?
- Similar subject height and width in frame?
- Similar camera height and distance?
- Similar direction/profile/gaze?
- Similar background continuity if a scene anchor is required?
- Same generated person and same generated scene when a continuity master image is required?
- No source text, watermark, UI, or unauthorized identity copied?

Reject and regenerate when composition is wrong, even if the person, product, and scene look attractive.
