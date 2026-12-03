"""
Module to compress an image and convert it to a Minecraft build.
"""
from typing import Optional

import numpy as np
import os.path as osp
from PIL import Image
from numpy.typing import NDArray
from glob import glob
import csv
import sys


class RGBColour:
    SHOW_WIDTH = 200

    def __init__(self, r: int, g: int, b: int) -> None:
        self.r = r
        self.g = g
        self.b = b

    def __str__(self):
        return f'RGB Colour {self.as_list()}'

    def __eq__(self, other: RGBColour) -> bool:
        return (self.r == other.r) and (self.g == other.g) and (self.b == other.b)

    def as_list(self) -> list[int]:
        return [self.r, self.g, self.b]

    def normed_distance_to(self, destination: RGBColour) -> float:
        return float(np.sqrt(np.sum(np.subtract(self.as_list(), destination.as_list()) ** 2)))

    def show(self) -> None:
        img_array = np.empty((RGBColour.SHOW_WIDTH, RGBColour.SHOW_WIDTH, 3), dtype=np.uint8)
        img_array[:, :, 0] = self.r
        img_array[:, :, 1] = self.g
        img_array[:, :, 2] = self.b
        Image.fromarray(img_array).show()


class MinecraftBlockData:
    def __init__(self):
        self._block_textures: list[MinecraftTexture] = []

    def get_block_textures(self, exception_names: Optional[list[str]] = None) \
            -> list[MinecraftTexture]:
        if len(self._block_textures) == 0:
            for path in glob(osp.join(MinecraftTexture.MINECRAFT_TEXTURE_DIR, '*.png')):
                self._block_textures.append(MinecraftTexture(osp.basename(path)[:-4]))

        if exception_names is not None:
            sub_list = []
            for block_texture in self._block_textures:
                if block_texture.name not in exception_names:
                    sub_list.append(block_texture)
            return sub_list

        return self._block_textures

    def from_name(self, name: str) -> MinecraftTexture:
        blocks = self.get_block_textures()
        for block in blocks:
            if block.name == name:
                return block
        raise ValueError(f'No block found with name {name}')


class ImageBlock:
    def __init__(self, rgb_data: NDArray):
        self.rgb_data = rgb_data
        self._average_colour: RGBColour = RGBColour(-1, -1, -1)

    @staticmethod
    def from_path(path: str) -> ImageBlock:
        if not osp.isfile(path):
            raise FileNotFoundError(f'File not found: {path}')
        img = Image.open(path).convert('RGB')
        return ImageBlock(np.asarray(img))

    def get_height(self) -> int:
        return np.shape(self.rgb_data)[0]

    def get_width(self) -> int:
        return np.shape(self.rgb_data)[1]

    def get_aspect_ratio(self) -> float:
        return self.get_width() / self.get_height()

    def get_average_colour(self) -> RGBColour:
        if self._average_colour == RGBColour(-1, -1, -1):
            r = round(np.mean(self.rgb_data[:, :, 0]))
            g = round(np.mean(self.rgb_data[:, :, 1]))
            b = round(np.mean(self.rgb_data[:, :, 2]))
            self._average_colour = RGBColour(r, g, b)
        return self._average_colour

    def get_shrinked(self, new_width: int) -> ImageBlock:
        width, height = self.get_width(), self.get_height()
        if new_width >= width:
            raise ValueError('New width must be less than current width')
        new_height = round(new_width / self.get_aspect_ratio())

        x_cutoffs = np.arange(0, width + 1, width // new_width)
        y_cutoffs = np.arange(0, height + 1, height // new_height)

        shrinked_rgb = np.empty((new_height, new_width, 3), dtype=np.uint8)

        for h_block in range(new_height):
            for w_block in range(new_width):
                x_start = x_cutoffs[w_block]
                x_end = x_cutoffs[w_block + 1]
                y_start = y_cutoffs[h_block]
                y_end = y_cutoffs[h_block + 1]

                block = ImageBlock(self.rgb_data[y_start:y_end, x_start:x_end, :])
                shrinked_rgb[h_block, w_block, :] = block.get_average_colour().as_list()

        return ImageBlock(shrinked_rgb)

    def show(self) -> None:
        img = Image.fromarray(self.rgb_data)
        img.show()

    def get_pixel_colour(self, x: int, y: int) -> RGBColour:
        r = int(self.rgb_data[y, x, 0])
        g = int(self.rgb_data[y, x, 1])
        b = int(self.rgb_data[y, x, 2])
        return RGBColour(r, g, b)

    def save(self, path) -> None:
        img = Image.fromarray(self.rgb_data)
        img.save(path)


class MinecraftTexture(ImageBlock):
    MINECRAFT_TEXTURE_DIR = 'blocks'

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(self._get_texture_array())

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return str(self)

    def __eq__(self, other) -> bool:
        return self.name == other.name

    def get_texture_path(self) -> str:
        return osp.join(MinecraftTexture.MINECRAFT_TEXTURE_DIR, f'{self.name}.png')

    def _get_texture_array(self) -> NDArray:
        texture_img = Image.open(self.get_texture_path())
        return np.asarray(texture_img.convert('RGB'))


class MinecraftTextureConversion:
    def __init__(self, source_image: ImageBlock, block_palette: list[MinecraftTexture]) -> None:
        self.source_image = source_image
        self.block_palette = block_palette
        self.texture_conversion = self._get_texture_conversion()

    def _get_texture_conversion(self) -> list[list[MinecraftTexture]]:
        width, height = self.source_image.get_width(), self.source_image.get_height()
        texture_averages = [texture.get_average_colour() for texture in self.block_palette]
        conversion: list[list[MinecraftTexture]] = []

        for y in range(height):
            conversion_line: list[MinecraftTexture] = []

            for x in range(width):
                source_pixel = self.source_image.get_pixel_colour(x, y)
                distances = [source_pixel.normed_distance_to(avg) for avg in texture_averages]
                closest = self.block_palette[np.argmin(distances)]
                conversion_line.append(closest)

            conversion.append(conversion_line)
        return conversion

    def save_instructions(self, path: str) -> None:
        with open(path, 'w', newline='') as file:
            csv_writer = csv.writer(file, delimiter=',')
            csv_writer.writerows(self.texture_conversion)

    def as_image(self) -> ImageBlock:
        width, height = self.source_image.get_width(), self.source_image.get_height()
        img_rgb = np.empty((height * 16, width * 16, 3), dtype=np.uint8)
        for x in range(width):
            for y in range(height):
                texture_rgb = self.texture_conversion[y][x].rgb_data
                img_rgb[y * 16:(y + 1) * 16, x * 16:(x + 1) * 16, :] = texture_rgb
        return ImageBlock(img_rgb)


def im_to_mc(source_img_path: str, new_width: int, exceptions: list[str]) \
        -> MinecraftTextureConversion:
    blocks = MinecraftBlockData().get_block_textures(exceptions)
    source_img = ImageBlock.from_path(source_img_path)
    shrinked_img = source_img.get_shrinked(new_width)
    return MinecraftTextureConversion(shrinked_img, blocks)


def main():
    # === Default behaviour
    source_img_path: str = 'test_images/IMG_5319.jpeg'
    output_dir: str = 'outputs'
    new_width: int = 30
    exceptions: list[str] = []

    if len(sys.argv) == 1:
        print('Call structure: <source_img_path> <output_dir> <new_width> <exception 1> '
              '<exception 2> ... <exception n>')

    if len(sys.argv) > 1:
        if len(sys.argv) < 4:
            raise ValueError('Not enough arguments')
        source_img_path = sys.argv[1]
        output_dir = sys.argv[2]
        new_width = int(sys.argv[3])
        for exception in sys.argv[4:]:
            exceptions.append(exception)

    mc = im_to_mc(source_img_path, new_width, exceptions)
    shrinked_img = mc.source_image
    shrinked_img.save(osp.join(output_dir, 'shrinked.png'))
    mc.save_instructions(osp.join(output_dir, 'instructions.csv'))
    mc.as_image().save(osp.join(output_dir, 'minecraft.png'))

    print()
    print('Saved as block image')
    print(f'{shrinked_img.get_width()} blocks wide, {shrinked_img.get_height()} blocks tall')
    print()


if __name__ == '__main__':
    main()
