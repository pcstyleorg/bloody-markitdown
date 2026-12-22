"""Writes cases.jsonl and pages.jsonl: what bs4 with html.parser makes of small malformed sources, and
digests of what it makes of the HTML fixtures. Run with the original's interpreter from this directory."""

import hashlib
import json
import random
import warnings
from pathlib import Path

from bs4 import BeautifulSoup
from bs4.element import (
    CData, Comment, Declaration, Doctype, NavigableString, ProcessingInstruction, RubyParenthesisString,
    RubyTextString, Script, Stylesheet, Tag, TemplateString,
)

warnings.simplefilter("ignore")
HERE = Path(__file__).parent
KINDS = {
    NavigableString: "Text", CData: "Cdata", Comment: "Comment", Doctype: "Doctype", Declaration: "Declaration",
    ProcessingInstruction: "Pi", Script: "Script", Stylesheet: "Style", TemplateString: "Template",
    RubyTextString: "RubyText", RubyParenthesisString: "RubyParen",
}

# One group per line: references in text, tags, end tags, comments, other declarations, raw text,
# white space, string classes, attributes, references in attributes, names, nesting, output.
SOURCES = [
    '', ' ', '\n', 'a', '<', '<<', '<<a>', '< a>', '&', '&a', '&am', '&amp', '&amp;', '&amp.', '&amp b',
    '&foo;', '&foo', '&foo-', '&foo-bar', '&foo.bar;', 'a&#', 'a&#x', 'a&#;b&#;<b>c</b>', '&#;<p>x</p>',
    '&#65', '&#65;', '&#65a', '&#65 b', '&#x41;', '&#X41g', '&#x;',
    '&#0;&#128;&#129;&#150;&#xD800;&#x110000;&#xFFFE;&#13;&#1;', '&#99999999999999999999999;',
    '<a', '<a ', '<a b', "<a b='c", "<a b='c>x</a>", "<a b= 'c>x</a>", '<a b =  "c>x</a>', '<a b=c/>x',
    "<a b='c'/>x", "<a b='c'd>x", "<a b='c'd='e'>x", '<a/b>x', '<a / b>x', '<a //>x</a>', '<a/ >x', '<a =b>x',
    '<a ==b>x', '<a b==c>x', '<a b= >x', '<a b=>x', '<a b"=\'c\'>x', '<a b"=\'c>x', '<a b="c""d">x',
    "<a 'b'>x", "<a b=c'd'>x", '<a"b>x', '<a b=\'x\' b="y" B=z>q', '<A HREF=X>y</A >z',
    '</a', '</', '</>', '</ a>', "</a b='>", "</a b='>'>x", '</1>x', '</1', 'x</p>y', '<p>a</b>b</p>',
    '<br>a</br>b</br>c', '<br/>a</br>b', '<img><img>a</img>b</img>c</img>d', '<p><br></p></br>x',
    '<!', '<!>', '<!->', '<!-->', '<!--->', '<!---->', '<!-- -->', '<!--\n-->', '<!--a--!>b', '<!--a--b-->',
    '<!--a--', '<!--a--!', '<!--a-', '<!--', '<!---', '<!--> x -->y', '<!-->x', '<!--a---->b', '<!--a--->b',
    '<!a>b', '<!a', '<!DOCTYPE html>x', '<!doctypehtml>', '<!DOCTYPE>', '<!DOCTYPE', '<!DOCTYPE html',
    '<!doctyp\xe9>x', '<!DOCTYPE\nhtml PUBLIC "-//W3C//DTD" "x>y">z',
    '<![CDATA[a]]>b', '<![CDATA[a', '<![CDATA[]]>', '<![cdata[a]]>b', '<![if IE]>a<![endif]>b', '<![if',
    '<![>x', '<![]>x', '<![x>y', '<![CDATA[a>b]]>c', '<![CDATA[a]>b', '<pre><![CDATA[]]></pre>',
    '<pre><!----></pre>',
    "<?xml version='1.0'?><a>b</a>", '<?php echo 1 ?>x', '<?', '<?x', '<?>',
    '<script>a<b>c</script>d', '<script>a</scriptx>b</script >c', '<script>a</script',
    "<script>a</script x='>", '<script>a&amp;b</script>c', '<SCRIPT>a</Script\n>b', '<script/>a<b>c</b>',
    '<script>', '<script></script>', '<script>a', '<script> </script>', '<style><!-- a --></style>b',
    '<style>a</style', '<xmp><b>a</b></xmp>', '<iframe><b></iframe>c', '<noembed><b></noembed>',
    '<noframes><b></noframes>', '<noscript><b>a</b></noscript>',
    '<title>a&amp;b<c>&lt;</title>d', '<title>a', '<title>a & b', '<title>a &# b; c',
    '<title>&#;&#;</title><p>', '<textarea> \n </textarea> \n ', '<textarea><p>&copy;</textarea><p>',
    '<title><!-- x --></title>', '<title>a</b>c</title>', '<plaintext>a</plaintext><b>&amp;',
    '<title/>a<b>c</b>', '<title></title >x',
    '<pre> \n </pre> \n ', '<pre><b> </b></pre> <b>  </b>', '<pre><p> </pre>  <p>  ',
    '<pre></pre><pre>  </pre>  ',
    '<rt>a<b>c</b></rt>d', '<ruby>x<rp>(</rp><rt>y</rt><rp>)</rp></ruby>',
    '<template>a<p>b</p><script>c</script>d</template>e', '<template><rt>a</template>b',
    '<template><!--a--></template>',
    "<p class=' a  b\tc\n'>x", "<p class=''>x", '<p class>x', "<p class='a\xa0b\u3000c'>x",
    "<a rel='x  y' rev=' z ' headers=' q  r '>", "<td headers=' q  r '><th headers=' s '>",
    "<form accept-charset=' a  b '>",
    "<object archive=' a  b '><iframe sandbox=' a  b '></iframe><output for=' a  b '><icon sizes=' a  b '><area rel=' a  b '><link rel=' a  b'>",
    "<p accesskey=' a  b ' dropzone=' c  d ' id=' e  f '>",
    "<a href='?a=1&b=2&copy=3&copy;4&amp;5&notit;&not;in&#65&#x41;&#;&#x;&unknown;&zz&'>",
    "<a b='&#128;&#129;&#0;&#13;&#1;&#127;&#xFDD0;&#x1FFFF;&#xD800;&#x110000;&#12;&#11;'>",
    "<a b='&CounterClockwiseContourIntegral;&aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;&ampaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;'>",
    "<a b='&amp&lt&gt;&quot&frac12x&there4;&thetasym;&NotSubset;&bne;'>",
    '&NotSubset;&bne;&NewLine;&Tab;&AMP;&fjlig;',
    '<p>\xe9\u4e2d\U0001f600<\xe9>&\xe9;</p>', "<a\xc9\u0130 B\xc9='\xc9'>x</a\xe9i\u0307>y",
    '<a b=\xe9\u4e2d>x', '<lin\u212a>a</link>b',
    '<div><p>a<div>b</p>c</div>d', '<table><tr><td>a<tr><td>b</table>c', '<b><i>a</b>b</i>c',
    '<ul><li>a<li>b</ul>c', '<html><body>a</html>b</body>c',
    'a\r\nb<p>\r\n</p>', '\x00<p>\x00</p>', '<p>\x0b</p>', '<p>\x1c</p>', '<p>\xa0</p>', '<p>\x0c \t</p>',
    "<meta charset=latin-1><meta http-equiv='Content-Type' content='text/html; charset=latin-1; x=y'><meta content='text/html; charset=x'><meta http-equiv=content-type content='charset=a;\n charset=b; Charset=c'>",
    '<p title=\'a"b\'>&lt;&amp;&gt;"\'</p><p title="a\'b"><p title=\'&quot;&apos;<&>\'><script>a<b&c</script><style>a>b</style>',
    '<p z=1 a=2 m=3 \xe9=4>', '<br></br><p/>x<hr/>',
]

PIECES = [
    '<', '>', '/', "'", '"', '=', ' ', '\n', '&', ';', '#', '!', '-', '--', '?', '[', ']', 'a', 'b', 'x', '1',
    'p', '<p>', '</p>', '<b>', '</b>', '<br>', '</br>', '<br/>', '<!--', '-->', '--!>', '<![CDATA[', ']]>',
    '<!DOCTYPE ', '<?', '?>', '<script>', '</script>', '</script', '<style>', '</style>', '<title>',
    '</title>', '<textarea>', '</textarea>', '<pre>', '</pre>', '<template>', '</template>', '<rt>', '</rt>',
    '&amp;', '&amp', '&lt', '&#65;', '&#x41;', '&#', '&#x', '&copy', '&copy;', '&not', '&notin;', '&#150;',
    '<a href=', "<a href='", '<a href="', 'class=', "<p class='a  b'", '\t', '\r', '\x0c', '\xe9', '\u4e2d',
    '\xa0', '<div>', '</div>', '<img src=x>', '</img>', '<plaintext>', '</', '<!', '<A', '<ScRiPt', 'text',
    '  ', '<xmp>', '</xmp>', '<iframe>', '</iframe>', '<li>', '</li>', '<table>', '</table>',
]


def outline(node):
    if not isinstance(node, Tag):
        return f'{KINDS[type(node)]}"{node}"'
    attrs = "".join(f' {k}="{" ".join(v) if isinstance(v, list) else v}"' for k, v in node.attrs.items())
    return f"{node.name}{attrs}({' '.join(outline(c) for c in node.contents)})"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def main():
    rng = random.Random(7)
    sources = SOURCES + ["".join(rng.choices(PIECES, k=rng.randint(4, 24))) for _ in range(150)]
    with open(HERE / "cases.jsonl", "w", newline="\n") as f:
        for source in sources:
            soup = BeautifulSoup(source, "html.parser")
            case = {"source": source, "tree": outline(soup), "text": soup.get_text("|", strip=True), "html": str(soup)}
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    with open(HERE / "pages.jsonl", "w", newline="\n") as f:
        for path in sorted((HERE.parent / "files").glob("*.html")):
            soup = BeautifulSoup(path.read_bytes(), "html.parser", from_encoding="utf-8")
            page = {"file": path.name, "text": digest(soup.get_text("\n", strip=True)), "html": digest(str(soup))}
            f.write(json.dumps(page) + "\n")


if __name__ == "__main__":
    main()
