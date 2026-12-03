# image-to-minecraft
Convert images to Minecraft blocks.

![Demo showing Statue of Liberty compressed then turned into Minecraft blocks](docs/demo.png)

## Usage
Download the `im_to_mc.py` file which relies on `numpy` and `pillow` in addition to the Python standard library.
The module assumes the presence of a directory at path `blocks` which contains 16x16 Minecraft textures with filenames `[block_name].png`.

To convert an image, you can either use the command line:
```
python im_to_mc.py <source_image_path> <output_directory> <output_width_in_blocks> <exception 1> ... <exception n>
```
or a script:
```
from im_to_mc import im_to_mc
mc = im_to_mc(input_path, width, exceptions)
mc.as_image().save(output_path)
```
