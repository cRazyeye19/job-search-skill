# A script, not the AI reviewer, settles words borrowed from the posting

A tailored resume that repeats a posting's words the base resume never uses reads as a stretch.
In the first live test the reviewer reverted such a word in one variant and kept the same word in
another, so judgment alone wasn't consistent. We decided `check_variant.py --posting` flags every
word of four or more letters that a changed field shares with the posting but not with the
resume, and a flagged word goes back to the resume's wording without debate. The reviewer still
judges plain-word stretches the script can't see.
