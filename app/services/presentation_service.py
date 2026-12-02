"""Dịch vụ chuẩn bị dữ liệu trình chiếu và bài giảng (Presentation Service).

Tổng hợp và chuyển đổi dữ liệu từ các phân hệ:
- Giáo án (Lesson Plans)
- Kho từ vựng & Phát âm (Vocabulary Bank)
- Ngân hàng câu hỏi & Bài tập (Question Bank & Exercises)
- Đề kiểm tra (Exams)
- Trò chơi tương tác lớp học (Classroom Games & Quiz)

Đóng gói thành các danh sách slide trực quan, chuẩn hóa cho màn hình máy chiếu.
"""

import os
import json
import random
from app.database.connection import get_db
from app.services.lesson_service import LessonService
from app.services.material_service import VocabService, TTSManager
from app.services.question_bank_service import QuestionBankService
from app.services.exam_service import ExamService
from app.services.exercise_service import ExerciseService


class PresentationService:
    """Tạo bộ slide trình chiếu linh hoạt cho lớp học."""

    @staticmethod
    def build_lesson_slides(lesson_id: int) -> list[dict]:
        """Tạo bộ slide hoàn chỉnh từ một giáo án."""
        lesson = LessonService.get_lesson_by_id(lesson_id)
        if not lesson:
            return []

        slides = []
        tb_name = lesson.get("textbook_name") or "Tiếng Anh"
        unit_name = lesson.get("unit") or ""
        grade = lesson.get("grade_level") or 8
        title = lesson.get("title") or "Bài học"

        # ── Slide 1: Bìa bài giảng ──
        slides.append({
            "type": "cover",
            "title": title,
            "subtitle": f"{tb_name} - Khối {grade} • {unit_name}",
            "topic": lesson.get("topic") or "",
            "badge": f"LỚP {grade}",
        })

        # ── Slide 2: Mục tiêu bài học (Objectives) ──
        if lesson.get("objectives"):
            slides.append({
                "type": "content",
                "title": "🎯 MỤC TIÊU BÀI HỌC (OBJECTIVES)",
                "content": lesson["objectives"],
                "icon": "🎯",
            })

        # ── Slide 3: Từ vựng trọng tâm (Vocabulary) ──
        if lesson.get("vocabulary"):
            # Có thể tách thành nhiều slide từ vựng nếu dài
            lines = [l.strip() for l in lesson["vocabulary"].split("\n") if l.strip()]
            slides.append({
                "type": "vocab_list",
                "title": "📖 TỪ VỰNG TRỌNG TÂM (VOCABULARY)",
                "items": lines,
                "icon": "📖",
            })

        # ── Slide 4: Ngữ pháp & Cấu trúc (Grammar) ──
        if lesson.get("grammar"):
            slides.append({
                "type": "grammar",
                "title": "⚡ CẤU TRÚC NGỮ PHÁP (GRAMMAR FOCUS)",
                "content": lesson["grammar"],
                "icon": "⚡",
            })

        # ── Slide 5: Nội dung bài giảng (Lesson Body) ──
        if lesson.get("content"):
            slides.append({
                "type": "content",
                "title": "📝 BÀI GIẢNG CHI TIẾT (LESSON CONTENT)",
                "content": lesson["content"],
                "icon": "📝",
            })

        # ── Slide 6: Ví dụ minh họa (Examples) ──
        if lesson.get("examples"):
            slides.append({
                "type": "content",
                "title": "💡 VÍ DỤ MINH HỌA (EXAMPLES)",
                "content": lesson["examples"],
                "icon": "💡",
            })

        # ── Slide 7: Bài tập vận dụng (Practice Exercises) ──
        if lesson.get("exercises"):
            slides.append({
                "type": "exercise",
                "title": "✍️ BÀI TẬP THỰC HÀNH (PRACTICE)",
                "content": lesson["exercises"],
                "icon": "✍️",
            })

        # ── Slide 8: Bài tập về nhà & Dặn dò (Homework) ──
        if lesson.get("homework") or lesson.get("notes"):
            hw_text = (lesson.get("homework") or "") + "\n\n" + (lesson.get("notes") or "")
            slides.append({
                "type": "homework",
                "title": "🏠 DẶN DÒ & BÀI TẬP VỀ NHÀ (HOMEWORK)",
                "content": hw_text.strip(),
                "icon": "🏠",
            })

        return slides

    @staticmethod
    def build_vocab_slides(grade_level: int = None, topic: str = None, limit: int = 30) -> list[dict]:
        """Tạo các slide Flashcard từ vựng kèm phiên âm, nghĩa, phát âm và hình ảnh."""
        vocabs = VocabService.get_all_vocab(
            search_query="",
            grade_filter=grade_level,
            topic_filter=topic,
        )
        if limit and len(vocabs) > limit:
            vocabs = vocabs[:limit]

        slides = []
        for idx, v in enumerate(vocabs, start=1):
            slides.append({
                "type": "vocab_card",
                "word": v.get("word") or "",
                "ipa": v.get("ipa") or "",
                "part_of_speech": v.get("part_of_speech") or "",
                "meaning": v.get("meaning") or "",
                "example": v.get("example") or "",
                "example_meaning": v.get("example_meaning") or "",
                "audio_path": v.get("audio_path") or "",
                "topic": v.get("topic") or "",
                "grade_level": v.get("grade_level"),
                "order_num": idx,
                "total": len(vocabs),
            })
        return slides

    @staticmethod
    def build_question_slides(
        exam_id: int = None,
        exercise_id: int = None,
        grade_level: int = None,
        limit: int = 25,
    ) -> list[dict]:
        """Tạo slide trình chiếu từng câu hỏi (kèm chức năng ẩn/hiện đáp án, giải thích)."""
        raw_questions = []

        if exam_id:
            raw_questions = ExamService.get_exam_questions(exam_id)
        elif exercise_id:
            raw_questions = ExerciseService.get_exercise_questions(exercise_id)
        else:
            raw_questions = QuestionBankService.get_all_questions(
                grade_filter=grade_level,
                status_filter="Hoạt động",
            )
            if limit and len(raw_questions) > limit:
                raw_questions = raw_questions[:limit]

        slides = []
        for idx, q in enumerate(raw_questions, start=1):
            oa = q.get("option_a") or ""
            ob = q.get("option_b") or ""
            oc = q.get("option_c") or ""
            od = q.get("option_d") or ""

            options = []
            if oa: options.append(("A", oa))
            if ob: options.append(("B", ob))
            if oc: options.append(("C", oc))
            if od: options.append(("D", od))

            slides.append({
                "type": "question",
                "order_num": idx,
                "total": len(raw_questions),
                "question_code": q.get("question_code") or f"CH{idx:02d}",
                "question_text": q.get("question_text") or "",
                "question_type": q.get("question_type") or "multiple_choice",
                "options": options,
                "correct_answer": q.get("correct_answer") or "",
                "explanation": q.get("explanation") or "",
                "points": q.get("marks") or q.get("points") or 1.0,
                "skill": q.get("skill") or "",
                "cognitive_level": q.get("cognitive_level") or "",
            })
        return slides

    @staticmethod
    def build_game_slides(game_type: str = "vocab_battle", grade_level: int = 8, count: int = 15) -> list[dict]:
        """Tạo bộ slide phục vụ trò chơi lớp học:

        1. 'vocab_battle': Lật thẻ từ vựng thi đấu Đội Đỏ vs Đội Xanh
        2. 'speed_quiz': Trắc nghiệm tốc độ tính giờ có điểm thưởng
        """
        if game_type == "vocab_battle":
            vocabs = VocabService.get_all_vocab(grade_filter=grade_level)
            random.shuffle(vocabs)
            vocabs = vocabs[:count]

            slides = [{
                "type": "game_intro",
                "title": "🎮 TRÒ CHƠI: ĐỐ VUI TỪ VỰNG (VOCAB BATTLE)",
                "rules": "1. Lớp chia làm 2 đội: Đội Đỏ 🔴 và Đội Xanh 🔵\n2. Mỗi lượt lật 1 thẻ từ vựng. Đội nào đoán đúng trước được +1 điểm!\n3. Đội đạt điểm cao nhất sau tất cả các câu sẽ giành chiến thắng!",
            }]

            for idx, v in enumerate(vocabs, start=1):
                slides.append({
                    "type": "game_vocab",
                    "order_num": idx,
                    "total": len(vocabs),
                    "word": v.get("word") or "",
                    "ipa": v.get("ipa") or "",
                    "part_of_speech": v.get("part_of_speech") or "",
                    "meaning": v.get("meaning") or "",
                    "example": v.get("example") or "",
                    "audio_path": v.get("audio_path") or "",
                })
            return slides

        else: # speed_quiz
            questions = QuestionBankService.get_all_questions(
                grade_filter=grade_level,
                type_filter="multiple_choice",
                status_filter="Hoạt động",
            )
            random.shuffle(questions)
            questions = questions[:count]

            slides = [{
                "type": "game_intro",
                "title": "⚡ TRÒ CHƠI: TRẮC NGHIỆM TỐC ĐỘ (SPEED QUIZ)",
                "rules": "1. Mỗi câu hỏi có 15 giây đếm ngược để suy nghĩ và đưa ra đáp án.\n2. Chọn đúng đáp án trước khi hết giờ để nhận điểm thưởng!\n3. Quan sát lời giải thích để ghi nhớ kiến thức.",
            }]

            for idx, q in enumerate(questions, start=1):
                oa = q.get("option_a") or ""
                ob = q.get("option_b") or ""
                oc = q.get("option_c") or ""
                od = q.get("option_d") or ""
                options = []
                if oa: options.append(("A", oa))
                if ob: options.append(("B", ob))
                if oc: options.append(("C", oc))
                if od: options.append(("D", od))

                slides.append({
                    "type": "game_quiz",
                    "order_num": idx,
                    "total": len(questions),
                    "question_text": q.get("question_text") or "",
                    "options": options,
                    "correct_answer": q.get("correct_answer") or "",
                    "explanation": q.get("explanation") or "",
                    "time_limit": 15,
                })
            return slides
