#pragma once

#include "falcon/gfx/gl.hpp"

namespace falcon {

// What the world's programs are drawn with: triangles, or patches of three corners while relativity is on and the card can cut them up.
[[nodiscard]] gl::GLenum terrainPrimitive();

class ShaderProgram {
public:
    ShaderProgram() = default;
    ShaderProgram(const char* name, const char* vertexSource, const char* fragmentSource);
    ~ShaderProgram();

    ShaderProgram(const ShaderProgram&) = delete;
    ShaderProgram& operator=(const ShaderProgram&) = delete;
    ShaderProgram(ShaderProgram&& other) noexcept;
    ShaderProgram& operator=(ShaderProgram&& other) noexcept;

    void use() const;
    [[nodiscard]] gl::GLint uniform(const char* name) const;

private:
    gl::GLuint id_ = 0;
    // The uniforms of the relativity library (util/relativity.hpp), when the program has it: use() brings them up to date.
    struct Relativity {
        gl::GLint momentum = -1, gamma = -1, beaming = -1, source = -1, sourceMomentum = -1, middle = -1, distance = -1, tick = -1;
        mutable unsigned revision = 0;
    };
    Relativity relativity_;
};

}  // namespace falcon
