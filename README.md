# Arnold Persistent Sequence Renderer (APSR)

A lightweight automated sequence rendering tool for Autodesk Maya and Arnold, designed to significantly reduce rendering time by reusing the Arnold RenderView IPR session.

APSR is particularly suitable for static environments with animated cameras, such as architectural visualization, interior visualization, product visualization, and 3D environment showcases.

## Overview

Traditional Arnold Render Sequence rendering may repeatedly translate and initialize scene data for every frame, resulting in significant overhead for complex scenes.

APSR uses Arnold RenderView's interactive rendering mechanism to maintain an active IPR session, automatically update the scene, detect rendering completion, save the rendered image, and proceed to the next frame.

This reduces unnecessary scene rebuilding without requiring a reduction in resolution or sampling quality.

## Performance

The following results were obtained from a complex 3D interior environment with camera animation.

| Rendering Method | Time per Frame |
| --- | ---: |
| Arnold Render Sequence | ~120 seconds |
| Arnold RenderView | ~13 seconds |
| APSR | ~14 seconds |

**Observed performance improvement: approximately 8.5× faster rendering, with an 88% reduction in per-frame rendering time.**

Initial scene preparation time is excluded from the APSR result. Performance improvements may vary depending on scene complexity, hardware, and render settings.

## Features

- Persistent Arnold IPR rendering session
- Automatic frame-by-frame rendering
- Automatic render completion detection
- Automatic image saving
- Automatic scene refresh
- Custom frame range and frame step
- Custom output directory and file naming
- EXR, PNG, and JPG output options (format support depends on the Arnold RenderView version)
- Skip existing frames and resume interrupted sequences
- Automatic save retry mechanism
- Configurable rendering timeout
- Rendering progress bar
- Average frame time and estimated remaining time
- Manual start and stop controls
- User-friendly graphical interface
- No additional third-party Python packages required

## Requirements

Tested environment:

| Component | Version |
| --- | --- |
| Operating System | Windows 11 |
| Autodesk Maya | 2025 |
| MtoA | 5.4.8.2 |
| Arnold Core | 7.3.7.2 |
| Python UI Framework | PySide6 |
| GPU | NVIDIA GeForce RTX 4070 Laptop GPU |

Other Maya and Arnold versions may work but have not been tested. The working sequence was reported on the configuration above; individual output formats and other configurations have not been independently verified. Test a few frames in your environment before a long render.

## Installation

1. Download [arnold_ipr_sequence_renderer.py](arnold_ipr_sequence_renderer.py) from this repository (or use **Code → Download ZIP**).
2. Open Autodesk Maya.
3. Open **Windows → General Editors → Script Editor**.
4. Switch to the Python tab.
5. Open or paste the downloaded Python script.
6. Execute the script.

The APSR graphical interface will appear automatically.

## Arnold RenderView Configuration

Before using APSR, open Arnold RenderView and configure the following settings:

| Setting | Recommended Value |
| --- | --- |
| Scene Updates | Enabled |
| Progressive Refinement | Enabled |
| Clear Scene on IPR Stop | Disabled |
| Test Resolution | 100% |
| Crop Region | Disabled |

Remove any conflicting custom IPR callbacks before starting the rendering sequence.

## Usage

1. Open your Maya scene.
2. Configure your Arnold render settings.
3. Select the correct rendering camera in Arnold RenderView.
4. Launch APSR.
5. Set the start frame, end frame, and frame step.
6. Select an output directory and image format.
7. Configure rendering stability settings if necessary.
8. Click **Start Rendering**.

APSR will automatically render, save, and advance through the selected frame range.

## Parameter Reference

| Parameter | Description |
| --- | --- |
| Start Frame | First frame of the rendering sequence |
| End Frame | Last frame of the rendering sequence |
| Frame Step | Interval between rendered frames |
| Output Folder | Destination directory for rendered images |
| File Prefix | Prefix used in output filenames |
| Image Format | Output image format |
| Frame Padding | Number of digits in frame numbering |
| Skip Existing Frames | Skip existing non-empty image files |
| Stop IPR When Finished | Stop IPR after completing the sequence |
| Save Delay | Waiting time before saving a completed frame |
| Frame Switch Delay | Waiting time before advancing to the next frame |
| Refresh Wait | Waiting time before triggering a manual refresh |
| Auto Refresh If Needed | Automatically refresh Arnold when necessary |
| Save Retries | Maximum number of save attempts per frame |
| Frame Timeout | Maximum allowed processing time per frame |
| Show ARV Status Log | Display Arnold RenderView status information |

## How It Works

APSR monitors the Arnold RenderView status bar through Qt and detects transitions between active rendering and completed rendering states.

Once a frame is considered complete, APSR saves the rendered image, advances the Maya timeline, and triggers an Arnold RenderView refresh when necessary.

The process repeats while maintaining the IPR session, avoiding explicit full-scene updates between frames.

## Limitations

- Primarily designed for static scenes with camera animation.
- Complex geometry, lighting, material, and simulation animations have not been extensively tested.
- Render completion detection depends on Arnold RenderView's internal UI status.
- Future Maya or Arnold updates may affect compatibility.
- Existing frame detection checks only whether the file is non-empty; it does not validate image integrity.
- When **Skip Existing Frames** is disabled, existing output files with matching names may be overwritten.
- Completion detection depends on the English Arnold RenderView status text and its format; other versions or interface languages may not work.
- Arnold RenderView must remain open and visible during rendering.
- Manual scene modifications during rendering may interrupt the process.
- RenderView output may differ from production rendering in some configurations.

Users should test a short sequence before rendering a complete animation.

## Roadmap

- Expanded Maya and Arnold version compatibility
- Persistent user preferences
- Maya Shelf integration
- Camera selection
- Missing frame detection
- Image integrity validation
- Improved error handling and logging
- Additional output format testing

## Contributing

Bug reports, feature requests, and contributions are welcome.

When reporting an issue, please include your Maya version, MtoA version, hardware configuration, and relevant Script Editor output.

## License

This project is released under the MIT License. See the LICENSE file for details.

## Disclaimer

APSR is an independent community-developed tool and is not affiliated with, endorsed by, or officially supported by Autodesk.

Autodesk Maya and Arnold are trademarks of their respective owners.

This software is provided as-is, without warranty of any kind. Users are responsible for verifying their rendered output and maintaining backups of their projects.
