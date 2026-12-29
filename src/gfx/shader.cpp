#include "falcon/gfx/shader.hpp"

#include "falcon/util/relativity.hpp"

#include <cctype>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace falcon {

static constexpr int kEyeUnit = static_cast<int>(relativity::kEyeUnit);
namespace {

gl::GLuint compile(gl::GLenum type, const char* source, const char* name) {
    const gl::GLuint shader = gl::CreateShader(type);
    gl::ShaderSource(shader, 1, &source, nullptr);
    gl::CompileShader(shader);

    gl::GLint ok = 0;
    gl::GetShaderiv(shader, gl::COMPILE_STATUS, &ok);
    if (ok == 0) {
        gl::GLint len = 0;
        gl::GetShaderiv(shader, gl::INFO_LOG_LENGTH, &len);
        std::vector<char> log(static_cast<std::size_t>(len > 1 ? len : 1));
        gl::GetShaderInfoLog(shader, len, nullptr, log.data());
        gl::DeleteShader(shader);
        throw std::runtime_error(std::string("shader '") + name + "' failed to compile: " +
                                 log.data());
    }
    return shader;
}

struct Binding {
    gl::GLuint index;
    std::string name;
};

// The game's shaders are written for GLSL 3.30 (OpenGL 3.3). For an OpenGL 3.1 context they are rewritten here as 1.40: the version line changes
// and "layout(location = N)" goes (1.40 has no such syntax), the places it named are bound with glBindAttribLocation / glBindFragDataLocation
// before linking instead. Everything else the shaders use (in/out, texture(), integer ops, flat) is already 1.30/1.40.
std::string adaptTo140(const char* source, bool vertex, std::vector<Binding>& attribs, std::vector<Binding>& fragOuts) {
    std::string out;
    out.reserve(std::strlen(source) + 32);
    gl::GLuint nextOut = 0;
    const char* p = source;
    while (*p != '\0') {
        const char* nl = std::strchr(p, '\n');
        std::string line(p, nl != nullptr ? static_cast<std::size_t>(nl - p) : std::strlen(p));
        p = nl != nullptr ? nl + 1 : p + std::strlen(p);
        // (a line's own leading whitespace)
        const auto firstNonSpace = [&]() {
            std::size_t i = 0;
            while (i < line.size() && (line[i] == ' ' || line[i] == '\t' || line[i] == '\r')) ++i;
            return i;
        };
        const std::size_t start = firstNonSpace();
        if (line.compare(start, 8, "#version") == 0 && line.find("330") != std::string::npos) {
            line = "#version 140";
        } else if (start < line.size() && line.compare(start, 6, "layout") == 0) {
            const std::size_t open = line.find('(', start);
            const std::size_t close = open == std::string::npos ? std::string::npos : line.find(')', open);
            const std::size_t loc = line.find("location", open == std::string::npos ? 0 : open);
            const std::size_t eq = loc == std::string::npos ? std::string::npos : line.find('=', loc);
            if (close != std::string::npos && eq != std::string::npos && eq < close) {
                const gl::GLuint index = static_cast<gl::GLuint>(std::strtoul(line.c_str() + eq + 1, nullptr, 10));
                const std::size_t semi = line.find(';', close);
                if (semi != std::string::npos) {
                    std::string decl = line.substr(close + 1, semi - close - 1);
                    std::size_t b = 0;
                    while (b < decl.size() && decl[b] == ' ') ++b;
                    const std::size_t e = decl.find_last_not_of(" \t\r");
                    decl = e == std::string::npos ? std::string() : decl.substr(b, e - b + 1);
                    // The name is the last identifier of the declaration.
                    std::size_t nameEnd = decl.size();
                    while (nameEnd > 0 && !(std::isalnum(static_cast<unsigned char>(decl[nameEnd - 1])) || decl[nameEnd - 1] == '_')) --nameEnd;
                    std::size_t nameStart = nameEnd;
                    while (nameStart > 0 && (std::isalnum(static_cast<unsigned char>(decl[nameStart - 1])) || decl[nameStart - 1] == '_')) --nameStart;
                    const std::string name = decl.substr(nameStart, nameEnd - nameStart);
                    if (!name.empty()) {
                        if (decl.compare(0, 2, "in") == 0 && vertex) attribs.push_back({index, name});
                        else if (decl.compare(0, 3, "out") == 0 && !vertex) fragOuts.push_back({index, name});
                    }
                    line = line.substr(0, start) + decl + ";" + line.substr(semi + 1);
                }
            }
        } else if (!vertex && line.compare(start, 3, "out") == 0 && start + 3 < line.size() && line[start + 3] == ' ') {
            // A fragment output with no location: one per picture can be bound to 0 (and each after it in order).
            const std::size_t semi = line.find(';', start);
            if (semi != std::string::npos) {
                std::string decl = line.substr(start + 3, semi - start - 3);
                while (!decl.empty() && decl.front() == ' ') decl.erase(decl.begin());
                std::size_t nameEnd = decl.size();
                while (nameEnd > 0 && !(std::isalnum(static_cast<unsigned char>(decl[nameEnd - 1])) || decl[nameEnd - 1] == '_')) --nameEnd;
                std::size_t nameStart = nameEnd;
                while (nameStart > 0 && (std::isalnum(static_cast<unsigned char>(decl[nameStart - 1])) || decl[nameStart - 1] == '_')) --nameStart;
                const std::string name = decl.substr(nameStart, nameEnd - nameStart);
                if (!name.empty()) fragOuts.push_back({nextOut++, name});
            }
        }
        out += line;
        if (nl != nullptr) out += '\n';
    }
    return out;
}

bool tessellationAvailable() { return !gl::openGl31Mode() && gl::PatchParameteri != nullptr && gl::contextMajor >= 4 && gl::glslVersion() >= 330; }

}  // namespace

gl::GLenum terrainPrimitive() { return relativity::enabled() && tessellationAvailable() ? gl::PATCHES : gl::TRIANGLES; }

ShaderProgram::ShaderProgram(const char* name, const char* vertexSource,
                             const char* fragmentSource) {
    // (the world's programs, and only they, have the stages that bend their triangles)
    const bool tessellated = terrainPrimitive() == gl::PATCHES && std::strncmp(name, "world", 5) == 0;
    const std::string vertexExpanded = relativity::expandShader(vertexSource, true, tessellated), fragmentExpanded = relativity::expandShader(fragmentSource, false);
    const bool endPortal = std::strstr(vertexSource, "#define END_PORTAL") != nullptr;
    vertexSource = vertexExpanded.c_str();
    fragmentSource = fragmentExpanded.c_str();
    std::string vertex140, fragment140;
    std::vector<Binding> attribs, fragOuts, unused;
    const bool legacy = gl::glslVersion() < 330;
    if (legacy) {
        vertex140 = adaptTo140(vertexSource, true, attribs, unused);
        fragment140 = adaptTo140(fragmentSource, false, unused, fragOuts);
        vertexSource = vertex140.c_str();
        fragmentSource = fragment140.c_str();
    }
    const gl::GLuint vs = compile(gl::VERTEX_SHADER, vertexSource, name);
    const gl::GLuint fs = compile(gl::FRAGMENT_SHADER, fragmentSource, name);

    id_ = gl::CreateProgram();
    for (const Binding& b : attribs) gl::BindAttribLocation(id_, b.index, b.name.c_str());
    for (const Binding& b : fragOuts) gl::BindFragDataLocation(id_, b.index, b.name.c_str());
    gl::AttachShader(id_, vs);
    gl::AttachShader(id_, fs);
    if (tessellated) {
        const gl::GLuint control = compile(gl::TESS_CONTROL_SHADER, relativity::tessControlShader().c_str(), name);
        const gl::GLuint evaluation = compile(gl::TESS_EVALUATION_SHADER, relativity::tessEvaluationShader(endPortal).c_str(), name);
        gl::AttachShader(id_, control);
        gl::AttachShader(id_, evaluation);
        gl::DeleteShader(control);  // (kept by the program until it goes)
        gl::DeleteShader(evaluation);
        gl::PatchParameteri(gl::PATCH_VERTICES, 3);
    }
    gl::LinkProgram(id_);
    gl::DeleteShader(vs);
    gl::DeleteShader(fs);

    gl::GLint ok = 0;
    gl::GetProgramiv(id_, gl::LINK_STATUS, &ok);
    if (ok == 0) {
        gl::GLint len = 0;
        gl::GetProgramiv(id_, gl::INFO_LOG_LENGTH, &len);
        std::vector<char> log(static_cast<std::size_t>(len > 1 ? len : 1));
        gl::GetProgramInfoLog(id_, len, nullptr, log.data());
        gl::DeleteProgram(id_);
        id_ = 0;
        throw std::runtime_error(std::string("shader '") + name + "' failed to link: " +
                                 log.data());
    }
    if (relativity::enabled()) {
        relativity_ = {uniform("uRelMomentum"), uniform("uRelGamma"),          uniform("uRelBeaming"),   uniform("uRelSource"),
                       uniform("uRelSourceMomentum"), uniform("uRelMiddle"), uniform("uRelDistance"), uniform("uRelTick"), 0};
        if (const gl::GLint table = uniform("uRelEye"); table >= 0) {
            gl::UseProgram(id_);
            gl::Uniform1i(table, kEyeUnit);
            if (const gl::GLint flow = uniform("uRelFlow"); flow >= 0) gl::Uniform1i(flow, static_cast<gl::GLint>(relativity::kFlowUnit));
        }
    }
}

ShaderProgram::~ShaderProgram() {
    if (id_ != 0) gl::DeleteProgram(id_);
}

ShaderProgram::ShaderProgram(ShaderProgram&& other) noexcept : id_(std::exchange(other.id_, 0)), relativity_(other.relativity_) {}

ShaderProgram& ShaderProgram::operator=(ShaderProgram&& other) noexcept {
    if (this != &other) {
        if (id_ != 0) gl::DeleteProgram(id_);
        id_ = std::exchange(other.id_, 0);
        relativity_ = other.relativity_;
    }
    return *this;
}

namespace {

// The table the colours are looked up in (relativity::eyeTable), on a texture unit that nothing else uses.
void bindEyeTable() {
    static gl::GLuint texture = 0;
    static double madeFor = -1.0;
    if (texture != 0 && madeFor == relativity::invisible()) return;
    madeFor = relativity::invisible();
    if (texture == 0) gl::GenTextures(1, &texture);
    gl::ActiveTexture(gl::TEXTURE0 + static_cast<gl::GLenum>(kEyeUnit));
    gl::BindTexture(gl::TEXTURE_2D, texture);
    gl::TexParameteri(gl::TEXTURE_2D, gl::TEXTURE_MIN_FILTER, static_cast<gl::GLint>(gl::LINEAR));
    gl::TexParameteri(gl::TEXTURE_2D, gl::TEXTURE_MAG_FILTER, static_cast<gl::GLint>(gl::LINEAR));
    gl::TexParameteri(gl::TEXTURE_2D, gl::TEXTURE_WRAP_S, static_cast<gl::GLint>(gl::CLAMP_TO_EDGE));
    gl::TexParameteri(gl::TEXTURE_2D, gl::TEXTURE_WRAP_T, static_cast<gl::GLint>(gl::CLAMP_TO_EDGE));
    gl::PixelStorei(gl::UNPACK_ALIGNMENT, 4);
    gl::TexImage2D(gl::TEXTURE_2D, 0, 0x8815 /* RGB32F */, relativity::kEyeColumns, relativity::kEyeRows, 0, 0x1907 /* RGB */, gl::FLOAT, relativity::eyeTable().data());
    gl::ActiveTexture(gl::TEXTURE0);
}

}  // namespace

void ShaderProgram::use() const {
    gl::UseProgram(id_);
    if (relativity_.momentum < 0) return;
    const relativity::FrameState& now = relativity::frame();
    if (relativity_.revision == now.revision) return;
    relativity_.revision = now.revision;
    bindEyeTable();
    gl::Uniform3f(relativity_.momentum, now.momentum[0], now.momentum[1], now.momentum[2]);
    if (relativity_.gamma >= 0) gl::Uniform1f(relativity_.gamma, now.gamma);
    if (relativity_.beaming >= 0) gl::Uniform1f(relativity_.beaming, static_cast<float>(relativity::beaming()));
    if (relativity_.source >= 0) gl::Uniform3f(relativity_.source, now.sourceBeta[0], now.sourceBeta[1], now.sourceBeta[2]);
    if (relativity_.sourceMomentum >= 0) gl::Uniform4f(relativity_.sourceMomentum, now.sourceMomentum[0], now.sourceMomentum[1], now.sourceMomentum[2], now.sourceGamma);
    if (relativity_.tick >= 0) gl::Uniform1f(relativity_.tick, relativity::enabled() ? static_cast<float>(20.0 / relativity::speedOfLight()) : 0.0f);
    if (relativity_.middle >= 0) gl::Uniform3f(relativity_.middle, now.sourceMiddle[0], now.sourceMiddle[1], now.sourceMiddle[2]);
    if (relativity_.distance >= 0) gl::Uniform1f(relativity_.distance, now.sourceDistance);
}

gl::GLint ShaderProgram::uniform(const char* name) const {
    return gl::GetUniformLocation(id_, name);
}

}  // namespace falcon
