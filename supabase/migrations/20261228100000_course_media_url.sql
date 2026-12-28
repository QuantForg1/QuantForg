-- Course photos can live on Cloudinary (url) instead of in the database (bytes).
ALTER TABLE public.course_media ADD COLUMN IF NOT EXISTS url text;
ALTER TABLE public.course_media ALTER COLUMN bytes DROP NOT NULL;
