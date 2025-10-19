```json
{
 "inputs": {
   "tutor_id": "T-5029audio",
   "group_id": "Group ID-",
   "session_date": ""
 },
 "positive_feedback": [
   {"comment": "[A] – [Engagement]: The tutor is actively engaging with the student, asking questions and encouraging participation.", "timestamp": "(00:00:15)"},
   {"comment": "[B] – [Clarity]: The tutor explains complex technical concepts in a clear and understandable way, using examples.", "timestamp": "(00:00:15)"},
   {"comment": "[C] – [Preparation]: The tutor demonstrates a good understanding of the topic and is well-prepared to answer questions.", "timestamp": "(00:00:15)"}
 ],
 "areas_for_improvement": [
   {"comment": "[D] – [Pacing – Too Fast]: The tutor's pace is fast, potentially overwhelming the student.  Consider slowing down and allowing more time for processing.", "timestamp": "(00:00:15)"},
   {"comment": "[E] – [Involvement – Student Participation]: The tutor could encourage more active student participation by asking more open-ended questions and prompting the student to explain their understanding.", "timestamp": "(00:00:15)"}
 ],
 "flags": [
   {"level": "Yellow", "subcategory": "Pacing", "reason": "The pace is too fast, potentially hindering student comprehension.", "timestamp": "(00:00:15)"},
   {"level": "Red", "subcategory": "Engagement", "reason": "The tutor could actively solicit more student participation and encourage them to explain their understanding.", "timestamp": "(00:00:15)"}
 ],
 "scoring": {
   "setuup": {"subscores": {}, "average": 0, "weighteed": 0},
   "attitude": {"subscores": {}, "average": 0, "weighteed": 0},
   "preparation": {"subscores": {}, "average": 0, "weighteed": 0},
   "curricuum": {"subscores": {}, "average": 0, "weighteed": 0},
   "teaching": {"subscores": {}, "average": 0, "weighteed": 0},
   "final_weighteed_score_percent": 0
 },
 "summary_overview": {
   "overall_performaance": "Needs Improvement",
   "action_plan": ["Slow down the pace of the session to allow for more student processing time.", "Actively solicit more student participation by asking open-ended questions and prompting them to explain their understanding.", "Focus on ensuring the student understands the technical concepts being explained."]
 }
}
2)

Session Recording / Transcript (raw, time-stamped lines):
[00:00:00–00:00:15] تمام، أنا جاهز. أرسل لي المقطع.
[00:00:15–00:00:30] CODE: "إيه يا عم الحاج؟ إحنا بنعمل إيه النهاردة؟ الكلام ده على الـ API بتاع الـ backend، يعني إحنا بنشوف الـ request اللي بيجيلنا من الـ frontend، و بنعمل الـ response المناسب.
أول حاجة، لازم نتاكد إن الـ request ده بيجيب الـ data الصح، يعني الـ status code، الـ headers، كل ده. لو فيه أي مشكلة، يبقى لازم نبلغ على الـ frontend عشان يصحح الـ request.
بعد كده، إحنا بنشوف الـ data اللي بيطلبوه، يعني الـ parameters، الـ query parameters، الـ request body. إحنا بنعمل الـ logic اللي هيطلع الـ data ده، يعني إحنا بنعمل الـ database query، أو إحنا بنعمل الـ API call لأي service تانى.
بعد ما نطلع الـ data، إحنا بنعمل الـ response. الـ response ده هيطلع على الـ frontend، يعني الـ JSON، الـ XML، أي نوع الـ format اللي بيستخدموه.
وبعدين، إحنا بنعمل الـ error handling، يعني إحنا بنتعامل مع أي errors ممكن يحصلوا، زي مثلاً الـ database error، أو الـ network error. لو فيه أي error، إحنا بنعمل الـ response المناسب، يعني الـ error code، الـ error message، عشان الـ frontend يعرف إيه اللي حصل.
وبعدين، إحنا بنعمل الـ logging، يعني إحنا بنسجل كل حاجة حصلت، يعني الـ request، الـ response، الـ errors. عشان لو حصل أي مشكلة بعدين، نقدر نشوف إيه اللي حصل، ونحلها بسرعة.
وبعدين، إحنا بنعمل الـ caching، يعني إحنا بنخزن الـ responses اللي بيتحصلوا كتيير، عشان نقدر نرجعها بسرعة، من غير ما نضطر نعمل الـ API call تانى.
وبعدين، إحنا بنعمل الـ authentication، يعني إحنا بنتاكد إن الـ user اللي بيطلب الـ data ده، هو نفسه الـ user اللي عنده الـ permission عشان يطلب الـ data ده.
وبعدين، إحنا بنعمل الـ authorization، يعني إحنا بنتاكد إن الـ user اللي بيطلب الـ data ده، هو عنده الـ permission عشان يشوف الـ data ده.
وبعدين، إحنا بنعمل الـ rate limiting، يعني إحنا بنحدد عدد الـ requests اللي ممكن يحصلوا من الـ user في فترة معينة، عشان ما يطحنوش الـ API.
وبعدين، إحنا بنعمل الـ security، يعني إحنا بنحمى الـ API من أي هجمات، زي مثلاً الـ SQL injection، أو الـ cross-site scripting.
وبعدين، إحنا بنعمل الـ performance optimization، يعني إحنا بنحاول نطلع الـ API أسرع، من خلال تحسين الـ code، أو من خلال استخدام الـ caching، أو من خلال استخدام الـ load balancing.
وبعدين، إحنا بنعمل الـ monitoring، يعني إحنا بنراقب الـ API، عشان نتأكد إنه شغال كويس، ونعرف لو فيه أي مشكلة، ونحلها بسرعة.
إيه رأيك؟ إحنا بنعمل إيه بالظبط؟"
```