source 'https://rubygems.org'

gem 'jekyll'

# The pages are plain HTML, so the build needs only these.
group :jekyll_plugins do
    gem 'jekyll-link-attributes'  # external links open in a new tab (external_links in _config.yml)
    gem 'jekyll-sitemap'          # /sitemap.xml, which robots.txt names
    gem 'jekyll-terser', :git => "https://github.com/RobertoJBeltran/jekyll-terser.git"  # minifies the demo scripts in assets/js/
end

# jekyll-link-attributes loads Nokogiri but does not declare it.
gem 'nokogiri'
