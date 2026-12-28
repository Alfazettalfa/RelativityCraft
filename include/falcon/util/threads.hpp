#pragma once

#include <memory>
#include <semaphore>
#include <thread>
#include <type_traits>
#include <utility>

// What a thread may not do as it stands with MinGW's runtime, and the way to do it instead.
namespace falcon {

// Runs `job` on a thread that nobody waits for: use this, never std::thread(...).detach().
//
// winpthreads (MinGW's threads) recycles the record of a finished thread as soon as it is detached. A thread that ends BEFORE detach() is called on it
// still holds that record in its exit callback, which waits for the loader lock while other threads start; if the next thread is given the record in the
// meantime, the callback gives it back a second time. Two running threads then share one record: a job runs twice or never, the second run uses the first
// one's freed memory, and join() throws. (That was the crash on opening a world, about one start in a hundred.) So the thread waits until it is detached.
template <class F>
void runDetached(F&& job) {
    auto detached = std::make_shared<std::binary_semaphore>(0);
    std::thread thread([detached, run = std::decay_t<F>(std::forward<F>(job))]() mutable {
        detached->acquire();
        run();
    });
    thread.detach();
    detached->release();
}

// The thread's own T, made on first use: `static thread_local std::vector<X>* slot = nullptr; auto& v = perThread(slot);`, never a thread_local object
// that has a destructor. MinGW emulates thread-local storage and frees it before the destructors run, which then free whatever has been put there since
// (heap corruption). A pointer needs no destructor; what it points to is kept, so this is for threads that live long and for small things.
template <class T, class... Args>
[[nodiscard]] T& perThread(T*& slot, Args&&... args) {
    if (slot == nullptr) slot = new T(std::forward<Args>(args)...);
    return *slot;
}

}  // namespace falcon
