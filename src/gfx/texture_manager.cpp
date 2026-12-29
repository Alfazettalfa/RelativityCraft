#include "falcon/gfx/texture_manager.hpp"

#include "falcon/util/log.hpp"

namespace falcon {

Image missingPicture() {
    Image image;
    image.width = image.height = 16;
    for (int i = 0; i < 16 * 16; ++i) {
        const unsigned char lit = (i % 16 < 8) == (i / 16 < 8) ? 0xF8 : 0x00;
        image.rgba.insert(image.rgba.end(), {lit, 0x00, lit, 0xFF});
    }
    return image;
}

ResourceLocation TextureManager::locationOf(const std::string& path) {
    const std::size_t colon = path.find(':');  // (a mod's texture: "examplemod:gui/icon.png")
    if (colon != std::string::npos) return ResourceLocation(path.substr(0, colon), "textures/" + path.substr(colon + 1));
    return ResourceLocation("minecraft", "textures/" + path);
}

std::optional<Image> TextureManager::decode(const ResourceManager& resources, const std::string& path) {
    const auto bytes = resources.readBytes(locationOf(path));
    if (!bytes) return std::nullopt;
    return decodePng(*bytes);
}

const Texture2D& TextureManager::get(const std::string& path) {
    if (const auto it = cache_.find(path); it != cache_.end()) return *it->second;

    auto image = decode(resources_, path);
    if (!image) {
        log::line("missing texture %s\n", locationOf(path).toString().c_str());
        missing_.insert(path);
        image = missingPicture();
    }
    return *cache_.emplace(path, std::make_unique<Texture2D>(*image, FilterMode::Nearest)).first->second;
}

const Texture2D* TextureManager::find(const std::string& path) {
    const Texture2D& texture = get(path);
    return missing_.contains(path) ? nullptr : &texture;
}

void TextureManager::add(const std::string& path, const Image& image) {
    cache_[path] = std::make_unique<Texture2D>(image, FilterMode::Nearest);
    missing_.erase(path);
}

std::vector<std::string> TextureManager::keys() const {
    std::vector<std::string> keys;
    keys.reserve(cache_.size());
    for (const auto& entry : cache_) keys.push_back(entry.first);
    return keys;
}

bool TextureManager::replace(const std::string& path, Texture2D& fresh) {
    const auto it = cache_.find(path);
    if (it == cache_.end()) return false;
    it->second->swap(fresh);
    missing_.erase(path);
    return true;
}

}  // namespace falcon
