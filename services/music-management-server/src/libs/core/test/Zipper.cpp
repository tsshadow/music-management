/*
 * Copyright (C) 2026 Emeric Poupon
 *
 * This file is part of LMS.
 *
 * LMS is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * LMS is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with LMS.  If not, see <http://www.gnu.org/licenses/>.
 */

#include <filesystem>
#include <fstream>
#include <memory>
#include <sstream>
#include <string>

#include <unistd.h>

#include <gtest/gtest.h>

#include "core/IZipper.hpp"

// Port of the upstream LMS zipper tests (169d726c): a zip whose creation failed must not
// end with a central directory, or unzip tools open it as complete with entries missing.
namespace lms::zip::tests
{
    namespace
    {
        // A directory under the system temp directory, removed with everything in it.
        class TmpDirectory
        {
        public:
            TmpDirectory()
                : _path{ std::filesystem::temp_directory_path() / ("lms-zipper-test-" + std::to_string(::getpid()) + "-" + std::to_string(_counter++)) }
            {
                std::filesystem::create_directories(_path);
            }
            ~TmpDirectory()
            {
                std::error_code ec;
                std::filesystem::remove_all(_path, ec);
            }
            TmpDirectory(const TmpDirectory&) = delete;
            TmpDirectory& operator=(const TmpDirectory&) = delete;

            const std::filesystem::path& path() const { return _path; }

        private:
            static inline int _counter{};
            std::filesystem::path _path;
        };

        constexpr std::string_view centralDirectoryHeader{ "PK\x01\x02" };
    } // namespace

    TEST(Zipper, completeZipHasCentralDirectory)
    {
        const TmpDirectory directory;
        const std::filesystem::path filePath{ directory.path() / "file.txt" };
        std::ofstream{ filePath } << "content";

        const std::unique_ptr<IZipper> zipper{ createArchiveZipper(EntryContainer{ Entry{ .fileName = "file.txt", .filePath = filePath } }) };

        std::ostringstream oss;
        while (!zipper->isComplete())
            zipper->writeSome(oss);

        EXPECT_NE(oss.str().find(centralDirectoryHeader), std::string::npos);
    }

    TEST(Zipper, missingFile)
    {
        const TmpDirectory directory;
        const std::filesystem::path filePath{ directory.path() / "file.txt" };
        std::ofstream{ filePath } << "content";

        std::ostringstream oss;
        {
            const std::unique_ptr<IZipper> zipper{ createArchiveZipper(EntryContainer{ Entry{ .fileName = "file.txt", .filePath = filePath }, Entry{ .fileName = "missing.txt", .filePath = directory.path() / "missing.txt" } }) };
            EXPECT_ANY_THROW(
                while (!zipper->isComplete()) {
                    zipper->writeSome(oss);
                });
        }

        // no central directory, even once the zipper is gone: the zip must not look complete
        EXPECT_EQ(oss.str().find(centralDirectoryHeader), std::string::npos);
    }
} // namespace lms::zip::tests
